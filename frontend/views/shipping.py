"""Enterprise 2: Shipping & Logistics dashboard (Shipment subsidiary)."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import agents_panel
import charts
import ui
from client import get, role
from i18n import T
from shared.config import FAILURE_RISK_BLOCK, LOAD_PORT, PLANTS

ui.guard("shipping")
ui.header("Shipping & Logistics", "Where each vessel is, when it arrives and whether it is fit to sail. Shipment is a separate subsidiary and shares only position, status, arrival times and voyage history")

internal = role() in ("Shipping Manager", "Global Administrator")
vessels = get("shipping", "/vessels/internal" if internal else "/vessels")
if not ui.check(vessels):
    st.stop()
v = pd.DataFrame(vessels)
route_wx = get("shipping", "/weather/routes") or {}
wx = route_wx.get("routes", {}) if isinstance(route_wx, dict) else {}
v["status_l"] = v.status.str.capitalize()
v["mode_l"] = v["mode"].str.capitalize()
v["cargo"] = [f"{t:,.0f} t {c}" if t else "-" for t, c in zip(v.cargo_ton.fillna(0), v.cargo_type.fillna(""))]
v["dest"] = v.destination.fillna("-")
# a vessel already at sea cannot stop mid-voyage: it finishes the trip and docks for maintenance on arrival
v["blocked"] = [(T("Dock after arrival") if stt == "sailing" else T("Yes")) if r > FAILURE_RISK_BLOCK else ""
                for r, stt in zip(v.failure_risk_14d.fillna(0), v.status)]
v["flags"] = v.data_flags.apply(lambda f: ", ".join(T(x)[:1].upper() + T(x)[1:] for x in f) if f else "")
v["route_weather"] = [f"{wx[d]['max_wave_m']:.1f} m, {T(wx[d]['risk'])}" if d in wx else "-" for d in v.destination]
tabs = st.tabs(["Fleet Overview", "Live Vessel Tracking", "Vessel Availability", "Voyage History", "ETA Prediction", "Ship Ranking",
                "Shipping Assignment", "Maintenance Status", "Agents"])

with tabs[0]:
    cnt = v.status.value_counts()
    ui.kpis([("Vessels", len(v), "fleet size"), ("Sailing", int(cnt.get("sailing", 0)), "GPS speed > 1.5 kn"),
             ("Berthed", int(cnt.get("berthed", 0)), "inside port geofence"), ("Anchored", int(cnt.get("anchored", 0)), "anchorage"),
             ("Maintenance", int(cnt.get("maintenance", 0)), "Port J yard", "warn"), ("Delayed", int((v.delay_hours > 0).sum()), "voyage log", "bad" if (v.delay_hours > 0).any() else "good"),
             ("Fleet capacity", f"{v.capacity_ton.sum():,} t", "19 vessels")])
    w = {T("Vessel"): 70, T("Status"): 95, T("Mode"): 100, T("Cargo"): 115, T("Destination"): 90, T("Arrives in (h)"): 100, T("Arrival range (± h)"): 125,
         T("Speed (kn)"): 85, T("Breakdown risk (14 d)"): 145, T("Must dock"): 135, T("Route weather"): 120}
    st.dataframe(charts.table(v, {"vessel": "Vessel", "status_l": "Status", "mode_l": "Mode", "cargo": "Cargo", "dest": "Destination",
                                  "eta_hours": "Arrives in (h)", "eta_range_hours": "Arrival range (± h)", "speed_kn": "Speed (kn)",
                                  "failure_risk_14d": "Breakdown risk (14 d)", "blocked": "Must dock", "route_weather": "Route weather"},
                              {"failure_risk_14d": "{:.0%}"}),
                 hide_index=True, use_container_width=True, height=charts.rows_height(len(v)),
                 column_config={k: st.column_config.Column(width=px_) for k, px_ in w.items()})
    st.caption(T("Must dock: chance of an engine breakdown in the next 14 days is above 50 %. A berthed or anchored vessel stays in port for maintenance; "
                 "a vessel at sea finishes its voyage and docks on arrival. Route weather: highest wave on the route to the destination for a departure now.")
               + " " + T("Source") + f": {route_wx.get('source', '-')}.")
    if wx:
        ui.section("Route weather", "Highest wave on each route for a departure now")
        rw = pd.DataFrame([{"plant": k, "wave": x["max_wave_m"], "risk": T(x["risk"]).capitalize()} for k, x in wx.items()])
        st.dataframe(charts.table(rw, {"plant": "Packing plant", "wave": "Max wave (m)", "risk": "Sailing risk"}, {"wave": "{:.2f}"}),
                     hide_index=True, use_container_width=True, height=charts.rows_height(len(rw)))

with tabs[1]:
    sel = st.selectbox("Highlight vessel GPS track (last 24 h)", ["none"] + list(v.vessel))
    fig = go.Figure()
    for p in PLANTS:
        fig.add_trace(go.Scattermap(lat=[LOAD_PORT["lat"], p["lat"]], lon=[LOAD_PORT["lon"], p["lon"]], mode="lines", line=dict(width=1, color="#94a3b8"),
                                    hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scattermap(lat=[p["lat"] for p in PLANTS], lon=[p["lon"] for p in PLANTS], mode="markers+text", text=[p["id"] for p in PLANTS],
                                textposition="top right", marker=dict(size=10, color="#1e3a5f"), name="Packing plant"))
    fig.add_trace(go.Scattermap(lat=[LOAD_PORT["lat"]], lon=[LOAD_PORT["lon"]], mode="markers+text", text=["Load Port"], marker=dict(size=13, color="#dc2626"), name="Load port"))
    colors = {"sailing": "#0f766e", "anchored": "#d97706", "berthed": "#16a34a", "maintenance": "#64748b"}
    for stt, grp in v.groupby("status"):
        fig.add_trace(go.Scattermap(lat=grp["lat"], lon=grp["lon"], mode="markers+text", text=grp["vessel"].str.replace("Ship ", ""), textposition="bottom center",
                                    marker=dict(size=11, color=colors.get(stt)), name=stt,
                                    hovertext=grp["vessel"] + " · " + grp["mode"] + " · " + grp["speed_kn"].astype(str) + " kn · dest " + grp["destination"].astype(str),
                                    hoverinfo="text"))
    if sel != "none":
        tr = pd.DataFrame(get("shipping", f"/vessels/{sel.replace(' ', '%20')}/track") or [])
        fig.add_trace(go.Scattermap(lat=tr.lat, lon=tr.lon, mode="lines+markers", line=dict(color="#7c3aed", width=3), marker=dict(size=4), name=f"{sel} track"))
    fig.update_layout(map=dict(style="carto-positron", center=dict(lat=-4.5, lon=117.5), zoom=3.6), height=560, margin=dict(l=0, r=0, t=0, b=0),
                      legend=dict(orientation="h", y=0, yanchor="bottom", x=0, xanchor="left", bgcolor="rgba(255,255,255,0.8)"))
    st.plotly_chart(fig, use_container_width=True, theme=None)
    st.caption("Status: geofence rule (proposal) and DBSCAN on GPS pings (course requirement). Positions are simulated IIoT data.")
    st.dataframe(charts.table(v.assign(g=v.status_geofence.str.capitalize(), d=v.status_dbscan.str.capitalize()),
                              {"vessel": "Vessel", "g": "Status (geofence)", "d": "Status (DBSCAN)", "dbscan_cluster_size": "DBSCAN cluster size",
                               "speed_kn": "Speed (kn)", "heading_deg": "Heading (°)", "wave_m_here": "Wave here (m)", "wind_kn_here": "Wind here (kn)",
                               "ping_age_h": "GPS age (h)", "flags": "Data flags"},
                              {"dbscan_cluster_size": "{:.0f}", "heading_deg": "{:.0f}", "ping_age_h": "{:.1f}"}),
                 hide_index=True, use_container_width=True, height=charts.rows_height(len(v)))

with tabs[2]:
    av = v[v.available_in_h.notna()].sort_values("available_in_h")
    fig = px.bar(av, x="available_in_h", y="vessel", orientation="h", color="mode", height=380, title="Hours until loaded and ready at load port (route rule Eq. 8)")
    fig.update_layout(yaxis={"categoryorder": "total descending"})
    charts.show(fig)
    st.caption("Laden vessels and maintenance vessels are not available for a new dispatch.")

with tabs[3]:
    voy = pd.DataFrame(get("shipping", "/voyages") or [])
    ui.kpis([("Voyages", len(voy), "historical"), ("Voyage events", int(voy.events.apply(len).sum()), "loading, berthing, delays"),
             ("Equipment delays", int(voy.events.apply(lambda e: sum(x["type"] == "equipment delay" for x in e)).sum()), "Weibull failure history"),
             ("On-time share", f"{voy.onTime.mean():.0%}", "<= 110 % of plan")])
    c1, c2 = st.columns(2)
    fig = px.box(voy, x="toPlant", y="durationHours", height=320, title="Sailing time by destination (hours)")
    charts.show(fig, c1)
    fig = px.scatter(voy, x="avgWaveM", y="durationHours", color="toPlant", height=320, title="Wave height vs duration")
    charts.show(fig, c2)
    q = st.text_input("Filter voyages (vessel or plant)")
    show = voy[voy.vesselName.str.contains(q, case=False) | voy.toPlant.str.contains(q, case=False)] if q else voy
    show = show.sort_values("departedAt", ascending=False).assign(dep=lambda x: x.departedAt.str.replace("T", " ").str[:16],
                                                                   arr=lambda x: x.arrivedAt.str.replace("T", " ").str[:16],
                                                                   ot=lambda x: x.onTime.map({True: T("Yes"), False: T("No")}))
    st.dataframe(charts.table(show, {"_id": "Voyage", "vesselName": "Vessel", "fromPort": "From", "toPlant": "To", "dep": "Departed", "arr": "Arrived",
                                     "distanceNm": "Distance (nm)", "avgSpeedKn": "Avg speed (kn)", "avgWaveM": "Avg wave (m)", "cargoTon": "Cargo (t)",
                                     "durationHours": "Duration (h)", "plannedHours": "Planned (h)", "ot": "On time"},
                              {"cargoTon": "{:,.0f}", "avgWaveM": "{:.2f}"}), hide_index=True, use_container_width=True, height=300)

with tabs[4]:
    m = get("shipping", "/models") or {}
    eta = m.get("eta", {})
    ui.kpis([("Model", "Random Forest", f"{eta.get('trees')} trees"), ("ETA MAE", f"{eta.get('mae_hours')} h", "hold-out 20 %, synthetic"),
             ("Train voyages", eta.get("train_voyages"), "of 282"), ("Weibull shape κ", m.get("maintenance", {}).get("kappa"), "κ > 1 = wear-out")])
    fi = pd.DataFrame(eta.get("feature_importance", {}).items(), columns=["feature", "importance"]).sort_values("importance")
    c1, c2 = st.columns(2)
    fig = px.bar(fi, x="importance", y="feature", orientation="h", height=300, title="RF feature importance")
    charts.show(fig, c1)
    moving = v[v.eta_hours.notna()]
    fig = go.Figure(go.Bar(x=moving.eta_hours, y=moving.vessel, orientation="h", error_x=dict(type="data", array=moving.eta_range_hours.fillna(0)),
                           marker_color="#0f766e"))
    fig.update_layout(height=300, title="Predicted ETA with range (sailing vessels)")
    charts.show(fig, c2)

with tabs[5]:
    plan = (get("orchestrator", "/runs/latest/plan") or {}).get("plan", [])
    if not plan:
        st.info("Ship ranking is produced by the Dispatch Planner during a scenario run. Trigger one in the Simulation Center.")
    for p in plan:
        if p.get("ranking"):
            st.markdown(f"**{p['plant_id']}** needs {p['cement_type']} · recommended **{p['vessel']}** (SAW {p['saw_score']})")
            st.dataframe(charts.table(pd.DataFrame(p["ranking"]), {"vessel": "Vessel", "saw_score": "SAW", "arrival_hours": "Arrival (h)", "capacity_ton": "Capacity (t)",
                                                                   "proven_calls": "Proven calls", "evidence": "Evidence", "wave_m": "Wave (m)",
                                                                   "failure_risk": "Failure risk 14 d"}, {"capacity_ton": "{:,.0f}", "failure_risk": "{:.0%}"}),
                         hide_index=True, use_container_width=True)

with tabs[6]:
    asg = get("shipping", "/assignments") or []
    if asg:
        a = pd.DataFrame(asg)
        a["at"] = a.get("assignedAt", pd.Series(dtype=str)).fillna("").str.replace("T", " ").str[:16]
        st.dataframe(charts.table(a, {"vessel": "Vessel", "plant_id": "Packing plant", "cement_type": "Cement type", "quantity_ton": "Quantity (t)",
                                      "at": "Assigned at", "status": "Status", "decision_id": "Decision"}, {"quantity_ton": "{:,.0f}"}),
                     hide_index=True, use_container_width=True)
    else:
        st.info("No confirmed assignments. Approve a decision in the Global Control Center.")

with tabs[7]:
    cols = ["vessel", "maintenance", "failure_risk_14d"] + (["engine"] if internal else [])
    mt = v[cols].copy()
    mt["maintenance"] = mt.maintenance.str.capitalize()
    if internal:
        mt = pd.concat([mt.drop(columns=["engine"]), pd.json_normalize(v.engine)], axis=1)
    st.dataframe(charts.table(mt.sort_values("failure_risk_14d", ascending=False),
                              {"vessel": "Vessel", "maintenance": "Maintenance status", "failure_risk_14d": "Failure risk 14 d (Weibull)",
                               "temperatureC": "Engine temperature (°C)", "vibrationMmS": "Vibration (mm/s)", "runningHoursSinceService": "Running hours since service"},
                              {"failure_risk_14d": "{:.0%}", "vibrationMmS": "{:.2f}", "runningHoursSinceService": "{:,.0f}"}),
                 hide_index=True, use_container_width=True, height=charts.rows_height(len(mt)))
    if not internal:
        st.caption("Engine sensor details are internal to Shipment and not shared with your role.")

with tabs[8]:
    agents_panel.render("shipping", {"Fleet Tracking": "/agents/fleet-tracking/run"})
