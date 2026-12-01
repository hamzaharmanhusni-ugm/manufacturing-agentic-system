"""Enterprise 2: Shipping & Logistics dashboard (Shipment subsidiary)."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import agents_panel
import charts
import livemap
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
tabs = st.tabs([T(x) for x in ["Fleet Overview", "Live Vessel Tracking", "Vessel Availability", "Voyage History", "ETA Prediction", "Ship Ranking",
                                 "Shipping Assignment", "Maintenance Status", "Agents"]])

with tabs[0]:
    cnt = v.status.value_counts()
    dock = v[v.blocked != ""]
    if len(dock):
        ui.alert(T("Must dock for maintenance") + ": " + ", ".join(f"{x.vessel} ({x.failure_risk_14d:.0%})" for x in dock.itertuples()),
                 T("Breakdown risk in the next 14 days is above 50 %, so these vessels are not offered for a new dispatch."), severity="critical")
    else:
        ui.alert(T("Every vessel is fit to sail"), T("No vessel has a 14-day breakdown risk above 50 %."), severity="info")
    charts.kpis([("Vessels", len(v), "fleet size"), ("Sailing", int(cnt.get("sailing", 0)), "GPS speed > 1.5 kn"),
             ("Berthed", int(cnt.get("berthed", 0)), "inside port geofence"), ("Anchored", int(cnt.get("anchored", 0)), "anchorage"),
             ("Maintenance", int(cnt.get("maintenance", 0)), "Port J yard", "warn"), ("Delayed", int((v.delay_hours > 0).sum()), "voyage log", "bad" if (v.delay_hours > 0).any() else "good"),
             ("Fleet capacity", f"{v.capacity_ton.sum():,} t", f"{len(v)} {T('vessels')}")])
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
        fig = go.Figure(go.Bar(x=rw.plant, y=rw.wave, text=rw.risk, textposition="outside", cliponaxis=False,
                               marker_color=[charts.tone(w, 2.5, 1.5, low_is_bad=False) for w in rw.wave],
                               hovertemplate="%{x}: %{y:.2f} m<extra></extra>"))
        fig.add_hline(y=2.5, line_dash="dash", line_color="#dc2626", annotation_text=T("2.5 m sailing limit"), annotation_position="top left")
        fig.update_layout(height=280, yaxis=dict(title=T("Max wave (m)"), range=[0, max(3, rw.wave.max() * 1.2)]))
        charts.show(fig)

with tabs[1]:
    NONE = T("None")
    sel = st.selectbox(T("Highlight vessel GPS track (last 24 h)"), [NONE] + list(v.vessel))
    track = None
    if sel != NONE:
        tr = pd.DataFrame(get("shipping", f"/vessels/{sel.replace(' ', '%20')}/track") or [])
        track = tr[["lat", "lon"]].values.tolist() if len(tr) else None
    livemap.show(get("orchestrator", "/world") or {}, height=560, names=True, track=track)
    st.caption(T("Positions are simulated IIoT data. Status comes from the port geofence rule (proposal) and is checked with DBSCAN on GPS pings (course requirement)."))
    ui.section("Vessel readings", "Latest GPS ping and local sea state")
    st.dataframe(charts.table(v.assign(g=v.status_geofence.str.capitalize(), d=v.status_dbscan.str.capitalize()),
                              {"vessel": "Vessel", "g": "Status (geofence)", "d": "Status (DBSCAN)", "speed_kn": "Speed (kn)",
                               "wave_m_here": "Wave here (m)", "wind_kn_here": "Wind here (kn)", "ping_age_h": "GPS age (h)", "flags": "Data flags"},
                              {"ping_age_h": "{:.1f}"}),
                 hide_index=True, use_container_width=True, height=charts.rows_height(len(v)),
                 column_config={T("Data flags"): st.column_config.Column(width=330)})

with tabs[2]:
    av = v[v.available_in_h.notna()].sort_values("available_in_h", ascending=False)
    av = av.assign(lbl=[T("ready now") if h < 0.05 else f"{h:.0f} h" for h in av.available_in_h], m=av["mode"].str.capitalize())
    fig = px.bar(av, x="available_in_h", y="vessel", orientation="h", color="m", height=90 + 30 * len(av), text="lbl",
                 title=T("Hours until the vessel is loaded and ready at the load port"),
                 color_discrete_map={"Loading": "#0f766e", "Anchored": "#1e3a5f", "Ballast": "#0284c7", "Discharging": "#b45309"},
                 labels={"available_in_h": T("Hours"), "m": T("Mode")})
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(xaxis_range=[0, max(av.available_in_h.max() * 1.15, 5)], yaxis=dict(title=None, categoryorder="total descending"))
    charts.show(fig)
    st.caption(T("Laden vessels and vessels in maintenance are not available for a new dispatch. Route rule: proposal Eq. 8."))

with tabs[3]:
    voy = pd.DataFrame(get("shipping", "/voyages") or [])
    charts.kpis([("Voyages", len(voy), "historical"), ("Voyage events", int(voy.events.apply(len).sum()), "loading, berthing, delays"),
             ("Equipment delays", int(voy.events.apply(lambda e: sum(x["type"] == "equipment delay" for x in e)).sum()), "Weibull failure history"),
             ("On-time share", f"{voy.onTime.mean():.0%}", "<= 110 % of plan")])
    c1, c2 = st.columns(2)
    fig = px.box(voy.sort_values("toPlant"), x="toPlant", y="durationHours", height=320, title=T("Sailing time by destination (hours)"),
                 color_discrete_sequence=["#0f766e"])
    fig.update_layout(xaxis_title=None, yaxis_title=T("Hours"))
    charts.show(fig, c1)
    fig = px.scatter(voy, x="avgWaveM", y="durationHours", color="onTime", height=320, title=T("Average wave height vs voyage duration"), opacity=0.75,
                     color_discrete_map={True: "#0f766e", False: "#b45309"}, hover_name="vesselName",
                     labels={"avgWaveM": T("Average wave (m)"), "durationHours": T("Duration (h)")})
    fig.for_each_trace(lambda t: t.update(name=T("On time") if t.name == "True" else T("Late")))
    charts.show(fig, c2)
    ui.section("Voyage log", "Newest first")
    q = st.text_input(T("Filter voyages (vessel or plant)"))
    show = voy[voy.vesselName.str.contains(q, case=False) | voy.toPlant.str.contains(q, case=False)] if q else voy
    show = show.sort_values("departedAt", ascending=False).assign(dep=lambda x: x.departedAt.str.replace("T", " ").str[:16],
                                                                   arr=lambda x: x.arrivedAt.str.replace("T", " ").str[:16],
                                                                   ot=lambda x: x.onTime.map({True: T("Yes"), False: T("No")}))
    st.dataframe(charts.table(show, {"_id": "Voyage", "vesselName": "Vessel", "toPlant": "To", "dep": "Departed", "arr": "Arrived",
                                     "distanceNm": "Distance (nm)", "avgWaveM": "Avg wave (m)", "cargoTon": "Cargo (t)",
                                     "durationHours": "Duration (h)", "plannedHours": "Planned (h)", "ot": "On time"},
                              {"cargoTon": "{:,.0f}", "avgWaveM": "{:.2f}"}), hide_index=True, use_container_width=True, height=300)

with tabs[4]:
    m = get("shipping", "/models") or {}
    eta = m.get("eta", {})
    charts.kpis([("Average ETA error", f"{eta.get('mae_hours')} h", "mean absolute error, 20 % hold-out"),
                 ("Model", "Random Forest", f"{eta.get('trees')} {T('trees')}"),
                 ("Training voyages", eta.get("train_voyages"), f"{T('of')} {(eta.get('train_voyages') or 0) + (eta.get('test_voyages') or 0)}"),
                 ("Weibull shape", m.get("maintenance", {}).get("kappa"), "above 1 means wear-out")])
    c1, c2 = st.columns(2)
    moving = v[v.eta_hours.notna()].sort_values("eta_hours", ascending=False)
    fig = go.Figure(go.Bar(x=moving.eta_hours, y=moving.vessel + "  " + moving.dest, orientation="h", marker_color="#0f766e",
                           error_x=dict(type="data", array=moving.eta_range_hours.fillna(0), color="#0f1b2d", thickness=1.5),
                           hovertemplate="%{y}: %{x:.1f} h<extra></extra>"))
    fig.update_layout(height=330, title=T("Predicted arrival in hours, with range (vessels at sea)"))
    charts.show(fig, c1)
    FEAT = {"distance_nm": "Distance", "avg_speed_kn": "Average speed", "wave_m": "Wave height", "cargo_ton": "Cargo", "plant_idx": "Destination plant",
            "month": "Month"}
    fi = pd.DataFrame(eta.get("feature_importance", {}).items(), columns=["feature", "importance"]).sort_values("importance")
    fi["feature"] = fi.feature.map(lambda k: T(FEAT.get(k, k)))
    fig = px.bar(fi, x="importance", y="feature", orientation="h", height=330, title=T("What drives the ETA prediction"), text="importance",
                 color_discrete_sequence=["#1e3a5f"])
    fig.update_traces(texttemplate="%{text:.0%}", textposition="outside", cliponaxis=False)
    fig.update_layout(xaxis=dict(tickformat=".0%", range=[0, fi.importance.max() * 1.2], title=None), yaxis_title=None)
    charts.show(fig, c2)

with tabs[5]:
    plan = (get("orchestrator", "/runs/latest/plan") or {}).get("plan", [])
    if not plan:
        st.info(T("Ship ranking is produced by the Dispatch Planner during a scenario run. Start one in the Simulation Center."))
    for p in plan:
        if p.get("ranking"):
            ui.section(f"{p['plant_id']} {T('needs')} {p['cement_type']}", f"{T('Recommended')}: {p['vessel']} · {T('score')} {p['saw_score']:.3f}")
            rk = pd.DataFrame(p["ranking"])
            st.dataframe(charts.table(rk, {"vessel": "Vessel", "saw_score": "Score", "arrival_hours": "Arrival (h)", "capacity_ton": "Capacity (t)",
                                           "proven_calls": "Proven calls", "evidence": "Data quality", "wave_m": "Wave (m)",
                                           "failure_risk": "Breakdown risk 14 d"}, {"saw_score": "{:.3f}", "capacity_ton": "{:,.0f}", "failure_risk": "{:.0%}",
                                                                                     "evidence": "{:.2f}", "wave_m": "{:.1f}", "proven_calls": "{:.0f}"}),
                         hide_index=True, use_container_width=True, height=charts.rows_height(len(rk)))
    if plan:
        st.caption(T("Score: SAW ranking with weights arrival 0.35, capacity 0.20, proven calls 0.20, data quality 0.15, wave 0.10. The highest score is recommended."))

with tabs[6]:
    asg = get("shipping", "/assignments") or []
    if asg:
        a = pd.DataFrame(asg)
        a["at"] = a.get("assignedAt", pd.Series(dtype=str)).fillna("").str.replace("T", " ").str[:16]
        a["st_l"] = a.status.astype(str).str.capitalize()
        st.dataframe(charts.table(a, {"vessel": "Vessel", "plant_id": "Packing plant", "cement_type": "Cement type", "quantity_ton": "Quantity (t)",
                                      "at": "Assigned at", "st_l": "Status", "decision_id": "Decision"}, {"quantity_ton": "{:,.0f}"}),
                     hide_index=True, use_container_width=True, height=charts.rows_height(len(a)))
    else:
        st.info(T("No confirmed assignments. Approve a decision in the Control Center."))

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
        st.caption(T("Engine sensor details are internal to Shipment and not shared with your role."))

with tabs[8]:
    agents_panel.render("shipping", {"Fleet Tracking": "/agents/fleet-tracking/run"})
