"""Enterprise 2: Shipping & Logistics API (port 8002), a separate subsidiary.
Store: MongoDB (Docker) document collections, camelCase nested documents.
Agent hosted here: Fleet Tracking Agent (proposal agent)."""
import math
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from fastapi import Depends, FastAPI, HTTPException  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from data.generate import generate_shipping  # noqa: E402
from shared.config import FAILURE_RISK_WARN, LOAD_PORT, OTHER_PORTS, PLANTS, WAVE_LIMIT_M  # noqa: E402
from shared.stores import Collection  # noqa: E402
from shared.geo import haversine_nm, sea_distance_nm  # noqa: E402
from shared.marine import departure_windows, voyage_window  # noqa: E402
from shared.ml_models import EtaModel, WeibullMaintenance, dbscan_status, geofence_status  # noqa: E402
from shared.security import setup  # noqa: E402

if Collection("vessels").count() == 0:
    generate_shipping()

vessels_c, voyages_c, weather_c, assign_c = (Collection(n) for n in ("vessels", "voyages", "weather", "assignments"))

ALL = {"read:shared", "read:internal", "agents", "simulate", "execute"}
POLICY = {  # G_2: shares only GPS position, vessel status, ETA and voyage history (proposal ch. 8)
    "global-orchestrator": {"read:shared", "agents", "simulate", "execute"},
    "global-admin": ALL, "shipping-portal": ALL,
    "manufacturer-portal": {"read:shared"},
}
app = FastAPI(title="Shipping API (Enterprise 2)", version="1.0",
              description="Shipment subsidiary: fleet, voyages, ETA. SYNTHETIC data.")
require = setup(app, "shipping", POLICY)

eta_model = EtaModel().fit(voyages_c.find())
weibull = WeibullMaintenance().fit()
PORTS = [LOAD_PORT, *OTHER_PORTS] + [{"id": p["id"], "lat": p["lat"], "lon": p["lon"]} for p in PLANTS]
LP = (LOAD_PORT["lat"], LOAD_PORT["lon"])
PLANT_XY = {p["id"]: (p["lat"], p["lon"]) for p in PLANTS}


INJECTED = set()   # routes where a simulation storm was injected; these keep the synthetic value
WEATHER = {"source": "synthetic weather store", "routes": {}}


def route_wave():
    """Highest wave per route during the voyage window. Live Open-Meteo forecast when reachable, synthetic otherwise;
    an injected simulation storm always wins so the scenarios stay reproducible."""
    out = {}
    for wp in weather_c.find():
        if wp["route"] in PLANT_XY:
            out[wp["route"]] = max(out.get(wp["route"], 0), max(f["waveHeightM"] for f in wp["forecast"]))
    windows = {}
    for pid in PLANT_XY:
        w = None if pid in INJECTED else voyage_window(pid)
        if w:
            out[pid] = w["max_wave_m"]
            windows[pid] = w
    WEATHER.update(source=(next(iter(windows.values()))["source"] + f", fetched {next(iter(windows.values()))['fetched']}") if windows
                   else "synthetic weather store (live forecast unavailable)", routes=windows)
    return out


PING_REF = {"t": None}  # newest ping in the fleet = "now" of the simulated AIS feed


def ping_age_h(doc):
    ref = PING_REF["t"] or datetime.now()
    return max(0.0, (ref - datetime.fromisoformat(doc["position"]["lastPingAt"])).total_seconds() / 3600)


def availability_h(doc):
    """Hours until the vessel is loaded and ready at the load port (route rule, Eq. 8)."""
    op, spd = doc["operation"], doc["spec"]["serviceSpeedKn"]
    pos = (doc["position"]["lat"], doc["position"]["lon"])
    m = op["mode"]
    timer = op.get("timerHours")
    if m == "loading":
        h = 12 if timer is None else timer
    elif m == "anchored":
        h = (18 if timer is None else timer) + 12
    elif m == "ballast":
        h = sea_distance_nm(pos, LP) / spd + 6 + 12
    elif m == "discharging":
        h = (18 if timer is None else timer) + sea_distance_nm(pos, LP) / spd + 6 + 12
    else:
        return None
    return h + op.get("delayHours", 0)


def fleet_view(internal=False):
    waves = route_wave()
    docs = vessels_c.find()
    PING_REF["t"] = max(datetime.fromisoformat(d["position"]["lastPingAt"]) for d in docs) if docs else None
    month = datetime.now().month
    voyages = voyages_c.find()
    out = []
    laden_rows = []
    for d in docs:
        op, pos = d["operation"], d["position"]
        geo = geofence_status(pos["lat"], pos["lon"], pos["speedKn"], PORTS)
        dbs, cluster = dbscan_status(d["gpsTrack"], PORTS)
        status = "maintenance" if op["mode"] == "maintenance" else geo
        risk = weibull.risk(d["engine"]["runningHoursSinceService"], d["engine"]["temperatureC"], d["engine"]["vibrationMmS"])
        nearest = min((wp for wp in weather_c.find()), key=lambda wp: haversine_nm((pos["lat"], pos["lon"]), (wp["lat"], wp["lon"])))
        v = {"vessel": d["vesselName"], "lat": pos["lat"], "lon": pos["lon"], "speed_kn": pos["speedKn"],
             "heading_deg": pos["headingDeg"], "capacity_ton": d["spec"]["capacityTon"], "cement_types": d["spec"]["cementTypes"],
             "cargo_ton": op["cargoTon"], "cargo_type": op["cargoType"], "destination": op["destination"],
             "mode": op["mode"], "status": status, "status_geofence": geo, "status_dbscan": dbs, "dbscan_cluster_size": cluster,
             "delay_hours": op.get("delayHours", 0), "assigned_plant": op.get("assignedPlant"),
             "wave_m_here": nearest["forecast"][0]["waveHeightM"], "wind_kn_here": nearest["forecast"][0]["windKn"],
             "ping_age_h": round(ping_age_h(d), 2), "evidence": round(max(0.05, 1 - ping_age_h(d) / 24), 3),
             "data_flags": [f for f, bad in (("stale GPS ping", ping_age_h(d) > 6), ("geofence/DBSCAN status conflict", geo != dbs and op["mode"] != "maintenance"),
                                            ("failure risk above 30 %", risk > FAILURE_RISK_WARN)) if bad],
             "failure_risk_14d": round(risk, 3), "maintenance": d["maintenance"]["status"],
             "available_in_h": availability_h(d), "eta_hours": None, "eta_range_hours": None}
        if internal:
            v["commercial"] = d["commercial"]
            v["engine"] = d["engine"]
        if op["mode"] == "laden":
            rem = sea_distance_nm((pos["lat"], pos["lon"]), PLANT_XY[op["destination"]])
            laden_rows.append((v, (rem, pos["speedKn"], waves.get(op["destination"], 1), op["cargoTon"], op["destination"], month)))
        elif op["mode"] == "ballast":
            v["eta_hours"] = round(sea_distance_nm((pos["lat"], pos["lon"]), LP) / max(pos["speedKn"], 6) + op.get("delayHours", 0), 1)
        out.append(v)
    if laden_rows:
        # RF was trained on full legs; scale its prediction by the remaining share of the leg.
        preds = eta_model.predict([r for _, r in laden_rows])
        for (v, r), (mu, sd) in zip(laden_rows, preds):
            full = sea_distance_nm(LP, PLANT_XY[r[4]])
            share = r[0] / full
            v["eta_hours"] = round(mu * share + v["delay_hours"], 1)
            v["eta_range_hours"] = round(sd * share, 1)
    return out, voyages, waves


@app.get("/vessels", tags=["fleet"])
def vessels(_=Depends(require("read:shared"))):
    return fleet_view()[0]


@app.get("/vessels/internal", tags=["fleet"])
def vessels_internal(_=Depends(require("read:internal"))):
    return fleet_view(internal=True)[0]


@app.get("/vessels/{name}/track", tags=["fleet"])
def track(name: str, _=Depends(require("read:shared"))):
    for d in vessels_c.find():
        if d["vesselName"] == name:
            return d["gpsTrack"]
    raise HTTPException(404, "vessel not found")


@app.get("/voyages", tags=["voyages"])
def voyages(_=Depends(require("read:shared"))):
    return voyages_c.find()


@app.get("/weather", tags=["weather"])
def weather(_=Depends(require("read:shared"))):
    return weather_c.find()


@app.get("/models", tags=["models"])
def models(_=Depends(require("read:shared"))):
    return {"eta": eta_model.metrics, "maintenance": weibull.metrics,
            "activity": {"proposal": "geofence rule", "course_extension": "DBSCAN (eps 1 nm, min_samples 6)"}}


@app.get("/assignments", tags=["execution"])
def assignments(_=Depends(require("read:shared"))):
    return assign_c.find()


# ------------------------------------------------------------------ agent (A2A endpoint)
@app.post("/agents/fleet-tracking/run", tags=["agents"])
def fleet_tracking(_=Depends(require("agents"))):
    t0 = time.perf_counter()
    fleet, voyages_all, waves = fleet_view()
    month = datetime.now().month
    calls = {}
    for vy in voyages_all:
        calls[(vy["vesselName"], vy["toPlant"])] = calls.get((vy["vesselName"], vy["toPlant"]), 0) + 1
    free = [v for v in fleet if v["available_in_h"] is not None and not v["assigned_plant"]]
    rows = [(sea_distance_nm(LP, PLANT_XY[p["id"]]), v["speed_kn"] if v["speed_kn"] > 6 else 10.5,
             waves.get(p["id"], 1.0), v["capacity_ton"], p["id"], month) for v in free for p in PLANTS]
    preds = iter(eta_model.predict(rows)) if rows else iter([])
    options = {p["id"]: [] for p in PLANTS}
    for v in free:
        for p in PLANTS:
            mu, sd = next(preds)
            if v["cargo_ton"] and v["destination"] and v["destination"] != p["id"]:  # cargo already loaded for another plant
                options[p["id"]].append({"vessel": v["vessel"], "arrival_hours": None, "capacity_ton": v["capacity_ton"], "proven_calls": 0,
                                         "evidence": v["evidence"], "wave_m": None, "failure_risk": v["failure_risk_14d"],
                                         "cement_types": v["cement_types"], "in_maintenance": False, "committed": True,
                                         "committed_to": f"{v['cargo_ton']:,.0f} t already loaded for {v['destination']}"})
                continue
            options[p["id"]].append({
                "vessel": v["vessel"], "arrival_hours": round(v["available_in_h"] + mu, 1), "arrival_range_hours": round(sd, 1),
                "capacity_ton": v["capacity_ton"], "proven_calls": calls.get((v["vessel"], p["id"]), 0),
                "evidence": v["evidence"], "wave_m": round(waves.get(p["id"], 1.0), 2), "failure_risk": v["failure_risk_14d"],
                "cement_types": v["cement_types"], "in_maintenance": False, "committed": False,
                "available_in_h": round(v["available_in_h"], 1), "delay_hours": v["delay_hours"]})
    for v in fleet:  # excluded vessels still reported so the planner can explain why
        if v not in free:
            for p in PLANTS:
                options[p["id"]].append({"vessel": v["vessel"], "arrival_hours": None, "capacity_ton": v["capacity_ton"],
                                         "proven_calls": 0, "evidence": v["evidence"], "wave_m": None,
                                         "failure_risk": v["failure_risk_14d"], "cement_types": v["cement_types"],
                                         "in_maintenance": v["mode"] == "maintenance", "committed": v["mode"] != "maintenance"})
    no_sail = [p for p, w in waves.items() if w > WAVE_LIMIT_M]
    risky = [v["vessel"] for v in fleet if v["failure_risk_14d"] > FAILURE_RISK_WARN]
    log = [f"Read IIoT GPS for {len(fleet)} vessels; geofence + DBSCAN activity detection",
           f"RF ETA for {len(free)} available vessels x {len(PLANTS)} plants (282-voyage model, MAE {eta_model.metrics['mae_hours']} h)",
           f"Weibull failure risk computed; above {int(FAILURE_RISK_WARN * 100)} %: {', '.join(risky) or 'none'}",
           f"Sailing not advised routes: {', '.join(no_sail) or 'none'}",
           f"Marine weather: {WEATHER['source']}"]
    return {"agent": "Fleet Tracking Agent", "enterprise": "shipping", "status": "Completed",
            "inputs": {"vessels": len(fleet), "voyage_history": len(voyages_all), "weather_points": 91},
            "outputs": {"fleet": fleet, "options": options, "sailing_not_advised": no_sail, "high_failure_risk": risky,
                        "route_wave_m": waves, "weather": WEATHER},
            "log": log, "duration_ms": round((time.perf_counter() - t0) * 1000, 1)}


@app.get("/weather/routes", tags=["weather"])
def weather_routes(_=Depends(require("read:shared"))):
    """Sea state now on each route (for the map): highest wave during a voyage that leaves now."""
    waves = route_wave()
    return {"source": WEATHER["source"], "routes": {pid: {"max_wave_m": round(w, 2),
            "risk": "not advised" if w > WAVE_LIMIT_M else ("high" if w >= 2.0 else ("medium" if w >= 1.5 else "low"))} for pid, w in waves.items()}}


@app.post("/agents/voyage-weather/run", tags=["agents"])
def voyage_weather(_=Depends(require("agents"))):
    """Voyage Weather Agent: marine forecast along every route, departure windows and delay tolerance."""
    t0 = time.perf_counter()
    route_wave()  # refresh the shared forecast cache and the injected-storm overrides
    plants, live = {}, 0
    for p in PLANTS:
        dw = None if p["id"] in INJECTED else departure_windows(p["id"])
        if dw:
            live += 1
            plants[p["id"]] = dw["windows"]
        else:  # synthetic store or injected storm: one flat window per 6 h using the route's synthetic wave
            w = route_wave().get(p["id"], 1.0)
            transit = sea_distance_nm(LP, PLANT_XY[p["id"]]) / 11
            plants[p["id"]] = [{"depart_in_h": d, "max_wave_m": round(w, 2), "risk": "not advised" if w > WAVE_LIMIT_M else "low",
                                "transit_h": round(transit, 1), "arrive_in_h": None if w > WAVE_LIMIT_M else round(d + transit, 1)} for d in range(0, 73, 6)]
    rough = [pid for pid, ws in plants.items() if ws[0]["risk"] in ("high", "not advised")]
    return {"agent": "Voyage Weather Agent", "enterprise": "shipping", "status": "Completed",
            "inputs": {"routes": len(PLANTS), "forecast": WEATHER["source"]},
            "outputs": {"plants": plants, "source": WEATHER["source"], "rough_now": rough},
            "log": [f"Marine forecast for {len(PLANTS)} routes ({live} live from Open-Meteo, {len(PLANTS) - live} synthetic or storm-injected)",
                    "Departure windows every 6 h for 72 h with transit time and wave delay",
                    f"Rough sea now: {', '.join(rough) or 'none'}"],
            "duration_ms": round((time.perf_counter() - t0) * 1000, 1)}


# ------------------------------------------------------------------ execution + simulation events
class Assignment(BaseModel):
    vessel: str
    plant_id: str
    cement_type: str
    quantity_ton: float
    decision_id: str = ""


@app.post("/assignments", tags=["execution"])
def assign(a: Assignment, _=Depends(require("execute"))):
    docs = vessels_c.find()
    for d in docs:
        if d["vesselName"] == a.vessel:
            d["operation"].update(assignedPlant=a.plant_id, assignedQty=a.quantity_ton, cargoType=a.cement_type)
    vessels_c.save(docs)
    rows = assign_c.find()
    rows.append({**a.model_dump(), "assignedAt": datetime.now().isoformat(timespec="seconds"), "status": "confirmed by Shipment"})
    assign_c.save(rows)
    return {"ok": True}


class Delay(BaseModel):
    vessel: str = "Ship N"
    hours: float = 60


@app.post("/events/vessel-delay", tags=["simulation"])
def vessel_delay(e: Delay, _=Depends(require("simulate"))):
    docs = vessels_c.find()
    for d in docs:
        if d["vesselName"] == e.vessel:
            d["operation"]["delayHours"] = d["operation"].get("delayHours", 0) + e.hours
    vessels_c.save(docs)
    return {"ok": True, "event": "vessel delay", **e.model_dump()}


class Weather(BaseModel):
    plants: list[str] = ["PP G", "PP I"]
    wave_m: float = 3.4


@app.post("/events/weather", tags=["simulation"])
def weather_event(e: Weather, _=Depends(require("simulate"))):
    pts = weather_c.find()
    for wp in pts:
        if wp["route"] in e.plants:
            for f in wp["forecast"]:
                f["waveHeightM"] = round(e.wave_m + (f["waveHeightM"] - 1) * 0.1, 2)
                f["windKn"] = round(f["windKn"] + 18, 1)
    weather_c.save(pts)
    INJECTED.update(e.plants)
    return {"ok": True, "event": "severe weather", **e.model_dump()}


@app.post("/reset", tags=["simulation"])
def reset(_=Depends(require("simulate"))):
    generate_shipping()
    INJECTED.clear()
    return {"ok": True}


# ------------------------------------------------------------------ live world (simulated clock)
DISCHARGE_H, WAIT_H, LOAD_H = 18, 6, 12  # port times (assumption, documented)


def _move(pos, target, nm):
    """Move along the straight sea leg toward target by nm nautical miles; returns (new_pos, arrived)."""
    dist = sea_distance_nm(pos, target)
    if dist <= nm or dist < 1:
        return target, True
    f = nm / dist
    return (pos[0] + (target[0] - pos[0]) * f, pos[1] + (target[1] - pos[1]) * f), False


def world_vessels(docs):
    return [{"vessel": d["vesselName"], "lat": d["position"]["lat"], "lon": d["position"]["lon"], "heading": d["position"]["headingDeg"],
             "mode": d["operation"]["mode"], "destination": d["operation"].get("destination"), "assigned": d["operation"].get("assignedPlant"),
             "cargo_ton": d["operation"].get("cargoTon", 0), "cargo_type": d["operation"].get("cargoType"),
             "delay_hours": round(d["operation"].get("delayHours", 0), 1), "timer_hours": d["operation"].get("timerHours"),
             "capacity_ton": d["spec"]["capacityTon"]} for d in docs]


class Tick(BaseModel):
    hours: float = 1.0


@app.post("/world/tick", tags=["live world"])
def world_tick(t: Tick, _=Depends(require("simulate"))):
    """Advance every vessel by t.hours through the voyage cycle:
    loading -> laden voyage (if assigned) -> discharging -> ballast to load port -> anchored -> loading."""
    docs, arrivals, departures = vessels_c.find(), [], []
    now = datetime.now().isoformat(timespec="seconds")
    for d in docs:
        op, pos = d["operation"], d["position"]
        h = t.hours
        if op.get("delayHours", 0) > 0:  # a delay holds the vessel in place first
            used = min(h, op["delayHours"])
            op["delayHours"] = round(op["delayHours"] - used, 2)
            h -= used
        if h <= 0 or op["mode"] == "maintenance":
            continue
        here = (pos["lat"], pos["lon"])
        spd = d["spec"]["serviceSpeedKn"]
        m = op["mode"]
        if m in ("laden", "ballast"):
            target = PLANT_XY.get(op.get("destination")) if m == "laden" else LP
            if target is None:
                continue
            new, arrived = _move(here, target, spd * h)
            pos["headingDeg"] = round(math.degrees(math.atan2(target[1] - here[1], target[0] - here[0])) % 360)
            pos.update(lat=round(new[0], 5), lon=round(new[1], 5), speedKn=0.3 if arrived else spd)
            if arrived and m == "laden":
                arrivals.append({"vessel": d["vesselName"], "plant_id": op["destination"], "cement_type": op.get("cargoType") or "PCC",
                                 "quantity_ton": op.get("cargoTon", 0)})
                op.update(mode="discharging", timerHours=DISCHARGE_H)
            elif arrived:
                op.update(mode="anchored", timerHours=WAIT_H, destination=None)
        else:
            op["timerHours"] = round((op.get("timerHours") if op.get("timerHours") is not None else (LOAD_H if m == "loading" else WAIT_H if m == "anchored" else DISCHARGE_H)) - h, 2)
            if op["timerHours"] <= 0:
                if m == "discharging":
                    op.update(mode="ballast", destination="Load Port", cargoTon=0, cargoType=None, timerHours=None)
                elif m == "anchored":
                    op.update(mode="loading", timerHours=LOAD_H)
                elif m == "loading":
                    if op.get("assignedPlant"):
                        op.update(mode="laden", destination=op["assignedPlant"], cargoTon=op.get("assignedQty") or d["spec"]["capacityTon"],
                                  timerHours=None, deliveredTo=op["assignedPlant"])
                        op["assignedPlant"] = None
                        departures.append({"vessel": d["vesselName"], "plant_id": op["destination"], "quantity_ton": op["cargoTon"]})
                        pos["speedKn"] = spd
                    else:
                        op["timerHours"] = 0  # loaded and waiting for orders at the load port
        pos["lastPingAt"] = now
        d["gpsTrack"] = (d.get("gpsTrack", []) + [{"ts": now, "lat": pos["lat"], "lon": pos["lon"], "speedKn": pos["speedKn"]}])[-48:]
    vessels_c.save(docs)
    return {"arrivals": arrivals, "departures": departures, "vessels": world_vessels(docs)}


@app.get("/world/state", tags=["live world"])
def world_get(_=Depends(require("read:shared"))):
    return {"vessels": world_vessels(vessels_c.find()), "route_wave_m": route_wave()}
