"""Real marine weather along each sea route (Open-Meteo Marine API: free, no key, CC BY 4.0).

The Fleet Tracking Agent uses it to judge the voyage window: the highest wave a vessel will meet between the factory
load port and a packing plant during the expected transit, and how much delay that implies (delay tolerance).
Falls back to the synthetic weather store when the API is unreachable or WEATHER_SOURCE=synthetic."""
import os
import time
from datetime import datetime

import httpx

from shared.config import LOAD_PORT, PLANTS, WAVE_LIMIT_M
from shared.geo import interpolate, sea_distance_nm

URL = "https://marine-api.open-meteo.com/v1/marine"
POINTS_PER_ROUTE = 5
CACHE_S = 1800
_cache = {"t": 0.0, "data": None}


def route_points(plant):
    a, b = (LOAD_PORT["lat"], LOAD_PORT["lon"]), (plant["lat"], plant["lon"])
    return [interpolate(a, b, (i + 1) / (POINTS_PER_ROUTE + 1)) for i in range(POINTS_PER_ROUTE)]


def fetch():
    """One request for every route point; per route, the max wave height at each 6-hour step for 7 days."""
    if os.getenv("WEATHER_SOURCE", "live") == "synthetic":
        return None
    if _cache["data"] is not None and time.time() - _cache["t"] < CACHE_S:
        return _cache["data"]
    pts = [(p["id"], ll) for p in PLANTS for ll in route_points(p)]
    try:
        r = httpx.get(URL, timeout=15, params={
            "latitude": ",".join(f"{ll[0]:.3f}" for _, ll in pts), "longitude": ",".join(f"{ll[1]:.3f}" for _, ll in pts),
            "hourly": "wave_height", "forecast_days": 7, "temporal_resolution": "hourly_6", "timezone": "Asia/Jakarta"})
        r.raise_for_status()
        rows = r.json()
        rows = rows if isinstance(rows, list) else [rows]
    except Exception:  # noqa: BLE001  offline or rate-limited: caller falls back to synthetic weather
        _cache.update(t=time.time(), data=None)
        return None
    routes = {}
    for (pid, _), row in zip(pts, rows):
        times = row["hourly"]["time"]
        waves = [w if w is not None else 0.0 for w in row["hourly"]["wave_height"]]
        cur = routes.setdefault(pid, {"time": times, "wave": [0.0] * len(waves)})
        cur["wave"] = [max(a, b) for a, b in zip(cur["wave"], waves)]
    data = {"fetched": datetime.now().isoformat(timespec="minutes"), "source": "Open-Meteo Marine API (live forecast)", "routes": routes}
    _cache.update(t=time.time(), data=data)
    return data


def delay_tolerance(max_wave_m, transit_h):
    """Speed loss from wave height (prototype assumption): <1.5 m none, 1.5-2.0 m +10 %, 2.0-2.5 m +20 %, >2.5 m not advised."""
    if max_wave_m > WAVE_LIMIT_M:
        return {"risk": "not advised", "extra_hours": None}
    k = 0.0 if max_wave_m < 1.5 else (0.10 if max_wave_m < 2.0 else 0.20)
    return {"risk": "low" if k == 0 else ("medium" if k < 0.2 else "high"), "extra_hours": round(transit_h * k, 1)}


def voyage_window(plant_id, depart_in_h=0.0, speed_kn=11.0):
    """Highest forecast wave during the transit window factory -> plant, with the implied delay. None when offline."""
    data = fetch()
    if not data or plant_id not in data["routes"]:
        return None
    plant = next(p for p in PLANTS if p["id"] == plant_id)
    transit_h = sea_distance_nm((LOAD_PORT["lat"], LOAD_PORT["lon"]), (plant["lat"], plant["lon"])) / max(speed_kn, 6)
    series = data["routes"][plant_id]["wave"]
    i0 = int(depart_in_h // 6)
    i1 = max(i0 + 1, int((depart_in_h + transit_h) // 6) + 1)
    window = series[i0:i1] or series[-1:]
    mx = round(max(window), 2)
    return {"plant_id": plant_id, "max_wave_m": mx, "transit_h": round(transit_h, 1), **delay_tolerance(mx, transit_h),
            "source": data["source"], "fetched": data["fetched"]}


def departure_windows(plant_id, speed_kn=11.0, horizon_h=72, step_h=6):
    """Every 6 h for the next 3 days: if a vessel leaves the factory load port then, what is the highest wave on the
    way, how long is the voyage with the weather delay, and when does it arrive. None when the forecast is offline."""
    data = fetch()
    if not data or plant_id not in data["routes"]:
        return None
    plant = next(p for p in PLANTS if p["id"] == plant_id)
    transit_h = sea_distance_nm((LOAD_PORT["lat"], LOAD_PORT["lon"]), (plant["lat"], plant["lon"])) / max(speed_kn, 6)
    series = data["routes"][plant_id]["wave"]
    out = []
    for dep in range(0, horizon_h + 1, step_h):
        i0, i1 = dep // 6, max(dep // 6 + 1, int((dep + transit_h) // 6) + 1)
        window = series[i0:i1] or series[-1:]
        mx = round(max(window), 2)
        tol = delay_tolerance(mx, transit_h)
        eta = None if tol["extra_hours"] is None else round(dep + transit_h + tol["extra_hours"], 1)
        out.append({"depart_in_h": dep, "max_wave_m": mx, "risk": tol["risk"], "transit_h": round(transit_h + (tol["extra_hours"] or 0), 1),
                    "arrive_in_h": eta})
    return {"plant_id": plant_id, "windows": out, "source": data["source"], "fetched": data["fetched"]}


def best_departure(windows, ready_in_h=0.0):
    """Earliest window at or after the vessel is ready whose sea is not 'not advised'; prefers low risk if it costs under 12 h."""
    ok = [w for w in windows if w["depart_in_h"] >= ready_in_h - 1e-9 and w["arrive_in_h"] is not None]
    if not ok:
        return None
    first = ok[0]
    calm = next((w for w in ok if w["risk"] == "low"), None)
    return calm if calm and calm["arrive_in_h"] - first["arrive_in_h"] <= 12 else first


if __name__ == "__main__":  # quick self-check: python -m shared.marine
    assert delay_tolerance(1.0, 40)["extra_hours"] == 0.0
    assert delay_tolerance(2.2, 40)["extra_hours"] == 8.0
    assert delay_tolerance(3.0, 40)["risk"] == "not advised"
    print(voyage_window("PP C") or "offline: synthetic fallback")
