"""A. Global Agentic Control Center: the live dispatch docket first, the ecosystem around it."""
import time

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import alarms
import charts
import docket
import ui
from i18n import T
from client import get, post, role
from shared.config import LOAD_PORT, PLANTS
from shared.rbac import can

ui.guard("global")
ui.header("Global Agentic Control Center", "Four enterprises, ten agents, one dispatch docket. Code decides, AI explains, people act.")

ov = get("orchestrator", "/overview")
if not ui.check(ov):
    st.stop()
k = ov["kpis"]
plants = get("manufacturer", "/plants")
vessels = get("shipping", "/vessels")
alarm_data = get("orchestrator", "/alarms") or {}
open_alarms = [x for x in alarm_data.get("alarms", []) if not x["acknowledged"]]
pend = ov["pending_decisions"]
n_plants = ov["packing_plants"]
n_vessels = len(vessels) if isinstance(vessels, list) else 19
delayed = k.get("vessels_delayed") or 0
# One rule everywhere (map, Live Operations, this sentence): critical = the stock lasts less than the fastest new delivery
# (12 h loading + sailing + 1 day reserve). Days left = usable stock / forecast P50 demand.
world_plants = (get("orchestrator", "/world") or {}).get("plants", [])
risk = sorted((w["days_left"], w["plant_id"]) for w in world_plants if w.get("status") == "critical" and w.get("days_left") is not None)
at_risk = list(dict.fromkeys(pid for _, pid in risk))

# One plain sentence first, so a visitor knows the state of the business before reading any number.
if at_risk:
    head = (f'{len(at_risk)} {T("plant critical") if len(at_risk) == 1 else T("plants critical")}: '
            f'{ui.e(at_risk[0])} {T("runs out in")} {risk[0][0]:.1f} {T("days")}.')
else:
    head = T("All packing plants have enough stock.")
head += " " + (f'{pend} {T("dispatch waits for your approval.") if pend == 1 else T("dispatches wait for your approval.")}' if pend
               else T("No dispatch waits for your approval."))
st.markdown('<style>.cc-now{background:var(--stock);border-radius:var(--r);box-shadow:var(--sh);padding:14px 18px;margin:0 0 12px;'
            'font-size:1.12rem;font-weight:650;color:var(--ink);line-height:1.4;display:flex;gap:10px;align-items:baseline}'
            '.cc-now .mk{width:10px;height:10px;flex:0 0 auto}'
            '[class*="st-key-ent-"]{background:var(--stock);border-radius:var(--r);box-shadow:var(--sh);padding:12px 14px 6px;gap:4px}'
            '[class*="st-key-ent-"] .ent{box-shadow:none;padding:0;background:transparent}'
            '[class*="st-key-ent-"] [data-testid="stMarkdownContainer"],[class*="st-key-ent-"] .stElementContainer{margin:0 !important}</style>'
            f'<div class="cc-now"><span class="mk m-{"fail" if at_risk else "ok"}"></span><span>{head}</span></div>', unsafe_allow_html=True)
ui.kpis([
    (T("To sign"), pend, T("dispatch decisions"), "appr" if pend else ""),
    (T("Plants at risk"), f"{len(at_risk)} {T('of')} {n_plants}", T("stock lasts less than the next delivery"), "bad" if at_risk else ""),
    (T("Vessels delayed"), f"{delayed} {T('of')} {n_vessels}", T("behind planned arrival"), "warn" if delayed else ""),
    (T("Open alarms"), len(open_alarms), T("need attention") if open_alarms else T("all clear"), "bad" if open_alarms else ""),
    (T("Enterprises online"), f"{ov['enterprises_connected']}/{ov['enterprises_total']}",
     T("all systems answering") if ov["enterprises_connected"] == ov["enterprises_total"] else T("check the enterprise systems"),
     "" if ov["enterprises_connected"] == ov["enterprises_total"] else "bad"),
])

# Two channels ----------------------------------------------------------------------------------
st.write("")
ch1, ch2 = st.columns(2, gap="medium")
with ch1:
    line = (f'{len(open_alarms)} {T("open alarm") if len(open_alarms) == 1 else T("open alarms")} &middot; '
            + docket.pill(alarms.short_title(open_alarms[0]), "fail")) if open_alarms else T("No open alarm.")
    st.markdown(f'<div class="notice info"><span class="t">{T("Channel 1 · Alarm to head office")}</span><br>{line}</div>', unsafe_allow_html=True)
    st.page_link("views/alert_history.py", label=T("Open Alert history"), icon=":material/notifications_active:")
with ch2:
    st.markdown(f'<div class="notice info"><span class="t">{T("Channel 2 · Prompt")}</span><br>'
                f'{T("Ask in your own words. Claude calls the agents and answers with their numbers.")}</div>', unsafe_allow_html=True)
    st.page_link("views/ask_agents.py", label=T("Ask the agents"), icon=":material/forum:")

alarms.panel()

# Enterprise ledger ---------------------------------------------------------------------------
eco = get("orchestrator", "/ecosystem") or []
PAGES = {"manufacturer": "views/manufacturer.py", "shipping": "views/shipping.py", "distribution": "views/distribution.py", "supplier": "views/supplier.py"}
ui.section("Enterprise ledger", "each enterprise runs its own API, database, agents and data-sharing policy")
for col, en in zip(st.columns(4, gap="small"), eco):
    with col, st.container(key=f"ent-{en['enterprise']}"):
        st.markdown(f'<div class="ent"><div class="ln"><span>{ui.chip(en["enterprise"])}</span>{ui.badge(en["status"])}</div>'
                    f'<div class="nm">{ui.e(en["name"])}</div>'
                    f'<div class="ln"><span>{len(en["agents"])} {T("agent") if len(en["agents"]) == 1 else T("agents")}'
                    f'{"" if en["active_agents"] else " · " + T("runs on demand")}</span>'
                    f'<span class="subtle">{T("synced") if en.get("sync") == "synced" else ui.e(T(en.get("sync") or ""))} {ui.hhmmss(en["last_communication"])}</span></div></div>',
                    unsafe_allow_html=True)
        st.page_link(PAGES[en["enterprise"]], label=T("Open dashboard"), icon=":material/arrow_forward:")

# The live docket -----------------------------------------------------------------------------
scen = get("orchestrator", "/scenarios") or []
labels = {s["title"]: s["key"] for s in scen}
runs0 = get("orchestrator", "/runs") or []
# Default the picker to the scenario of the docket shown below, so the two never disagree.
shown_key = runs0[0].get("scenario") if runs0 else None
keys = list(labels.values())
st.write("")
bar1, bar2, bar3 = st.columns([2.2, 1, 1], vertical_alignment="center")
pick = bar1.selectbox("Open a new docket from an event", list(labels), index=keys.index(shown_key) if shown_key in keys else 0,
                      label_visibility="collapsed", help="Open a new dispatch docket from this event")
if bar2.button(":material/play_arrow: Run", type="primary", use_container_width=True, disabled=not can(role(), "simulate")):
    try:
        post("orchestrator", f"/scenarios/{labels[pick]}/run", {"role": role()})
    except RuntimeError as ex:
        st.error(str(ex))
    time.sleep(0.4)
    st.rerun()
bar3.page_link("views/simulation.py", label=T("Full scenario analysis"), icon=":material/analytics:")


@st.fragment(run_every=1.5)
def live_docket():
    runs = get("orchestrator", "/runs") or []
    if not runs:
        st.markdown('<div class="dk-head"><div><div class="lbl">Dispatch docket</div><div class="no">No docket open</div></div>'
                    '<div class="meta"><div><span class="lbl">Next step</span><b>Choose an event above and press Run</b></div></div></div>',
                    unsafe_allow_html=True)
        return
    run = get("orchestrator", f"/runs/{runs[0]['id']}")
    docket.render(run, key="cc")


live_docket()

# Supply chain -------------------------------------------------------------------------------
ui.section("Supply chain", "packing plant stock and the live fleet")
SCOL = {0: "#0f766e", 1: "#d97706", 2: "#dc2626"}
VCOL = {"sailing": "#0284c7", "anchored": "#b45309", "berthed": "#1e3a5f", "maintenance": "#9aa8bb"}
if ui.check(vessels):
    v = pd.DataFrame(vessels)
    wst = {}
    for pl in (get("orchestrator", "/world") or {}).get("plants", []):
        rank = {"critical": 2, "watch": 1, "safe": 0}.get(pl.get("status"), 0)
        wst[pl["plant_id"]] = max(wst.get(pl["plant_id"], 0), rank)
    fig = go.Figure()
    for p in PLANTS:  # sea routes factory -> plant
        fig.add_trace(go.Scattermap(lat=[LOAD_PORT["lat"], p["lat"]], lon=[LOAD_PORT["lon"], p["lon"]], mode="lines",
                                    line=dict(width=2, color="#38bdf8"), opacity=0.6, hoverinfo="skip", showlegend=False))
    for stt, grp in v.groupby("status"):
        fig.add_trace(go.Scattermap(lat=grp["lat"], lon=grp["lon"], mode="markers", showlegend=False, marker=dict(size=9, color=VCOL.get(stt)),
                                    text=grp["vessel"] + " · " + grp["mode"] + " · ETA " + grp["eta_hours"].astype(str) + " h", hoverinfo="text"))
    fig.add_trace(go.Scattermap(lat=[p["lat"] for p in PLANTS], lon=[p["lon"] for p in PLANTS], mode="markers+text", text=[p["id"] for p in PLANTS],
                                textposition="top right", textfont=dict(color="#1e3a5f", size=13), showlegend=False, hoverinfo="text",
                                marker=dict(size=17, color=[SCOL[wst.get(p["id"], 0)] for p in PLANTS])))
    fig.add_trace(go.Scattermap(lat=[LOAD_PORT["lat"]], lon=[LOAD_PORT["lon"]], mode="markers+text", text=[T("Factory (load port)")],
                                textposition="bottom right", textfont=dict(color="#1e3a5f", size=13), showlegend=False, marker=dict(size=20, color="#1e3a5f")))
    # ponytail: fixed view that fits PP A (105.9 E) to PP I (131.3 E) at dashboard width; recompute if plants move
    fig.update_layout(map=dict(style="carto-voyager", center=dict(lat=-4.6, lon=118.6), zoom=4.35), height=470, margin=dict(l=0, r=0, t=0, b=0))
    st.plotly_chart(fig, use_container_width=True, theme=None)  # map: keeps its own zero margins
    chips = [("#0f766e", "Safe"), ("#d97706", "Watch"), ("#dc2626", "Critical"), ("#1e3a5f", "Factory main silos (load port)")] +             [(c, f"Vessel {k}") for k, c in VCOL.items()]
    st.markdown('<div style="display:flex;flex-wrap:wrap;gap:6px 14px;margin:-6px 0 14px;font-size:.8rem;color:#3b4a63">'
                + "".join(f'<span><span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:{c};margin-right:6px;vertical-align:-1px"></span>{T(t)}</span>'
                          for c, t in chips)
                + f'<span style="color:#5b6b80">· {T("Packing plant colour = silo status (stock vs delivery lead time)")}</span></div>', unsafe_allow_html=True)
m1, m2 = st.columns([1.15, 1], gap="large")
if ui.check(plants):
    with m1:
        d = pd.DataFrame([{"Plant": p["plant_id"], "Type": s["cement_type"], "Usable t": s["usable_ton"], "Stock-out d": s["stockout_days"],
                           "Cover d": s["days_of_cover"], "Incoming t": s["incoming_ton"]} for p in plants for s in p["series"]])
        fig = px.bar(d, x="Plant", y="Usable t", color="Type", barmode="group", hover_data=["Cover d", "Stock-out d"],
                     color_discrete_map={"PCC": "#0f766e", "OPC": "#1e3a5f"})
        fig.update_layout(title=dict(text=T("Usable stock by plant and cement type (t)"), font=dict(size=14)), legend_title_text="", height=330,
                          margin=dict(l=8, r=16, t=48, b=8), legend=dict(orientation="h", y=1.08, x=1, xanchor="right"), bargap=0.25)
        charts.show(fig)
        bott = d.sort_values("Stock-out d").head(4)
        st.markdown('<table class="rt"><tr><th>' + T("Earliest stock-out") + '</th><th class="n">' + T("Days") + '</th><th class="n">' + T("Days of cover")
                    + '</th><th class="n">' + T("Incoming t") + '</th></tr>'
                    + "".join(f'<tr><td><b>{r["Plant"]}</b> {r["Type"]}</td><td class="n {"late" if r["Stock-out d"] < 3 else ""}">{r["Stock-out d"]}</td>'
                              f'<td class="n">{r["Cover d"]}</td><td class="n">{r["Incoming t"]:,.0f}</td></tr>' for _, r in bott.iterrows())
                    + "</table>", unsafe_allow_html=True)
if ui.check(vessels):
    with m2:
        st.markdown(f'<div style="font-weight:600;font-size:.95rem;margin:6px 0 8px">{T("Vessels under way, nearest arrival first")}</div>', unsafe_allow_html=True)
        moving = v[v.eta_hours.notna()].sort_values("eta_hours")
        st.markdown('<table class="rt"><tr><th>' + T("Vessel") + '</th><th>' + T("Leg") + '</th><th>' + T("Destination") + '</th><th class="n">ETA h</th><th class="n">±</th><th class="n">'
                    + T("Delay h") + '</th></tr>'
                    + "".join(f'<tr><td><b>{r["vessel"]}</b></td><td>{T(r["mode"].capitalize())}</td><td>{ui.e(r["destination"] if pd.notna(r["destination"]) else "-")}</td>'
                              f'<td class="n">{r["eta_hours"]}</td>'
                              f'<td class="n">{r["eta_range_hours"] if pd.notna(r["eta_range_hours"]) else "-"}</td>'
                              f'<td class="n {"late" if r["delay_hours"] else ""}">{(r["delay_hours"] if pd.notna(r["delay_hours"]) else 0):.0f}</td></tr>'
                              for _, r in moving.iterrows())
                    + "</table>", unsafe_allow_html=True)

# Agents and their messages -------------------------------------------------------------------
a1, a2 = st.columns([1.3, 1], gap="medium")
with a1:
    agents = get("orchestrator", "/agents") or []
    counts = {s: sum(a["status"] == s for a in agents) for s in ("Running", "Requires human approval", "Completed", "Failed", "Idle")}
    ui.section("Agent registry", " &nbsp; ".join(f"{ui.badge(s)} {n}" for s, n in counts.items() if n))
    st.markdown(ui.agent_grid(agents), unsafe_allow_html=True)
with a2:
    ui.section("Cross-enterprise message log", "agent to agent, newest first")
    msgs = get("orchestrator", "/messages?limit=40") or []
    with st.container(height=470, border=False):
        st.markdown(ui.message_log(msgs) if msgs else '<div class="subtle">No agent traffic yet.</div>', unsafe_allow_html=True)

# Decision history + pull channel ------------------------------------------------------------
decs = get("orchestrator", "/decisions") or []
hist = [d for d in decs if d["status"] != "Requires human approval"]
if hist:
    with st.expander(f"Decision history ({len(hist)} signed or superseded)"):
        st.markdown(f'<table class="rt"><tr><th>Decision</th><th>Run</th><th>Action</th><th>Status</th><th>By</th><th>At</th><th>{T("Reason")}</th></tr>'
                    + "".join(f'<tr><td>{d["id"]}</td><td>{d["run_id"]}</td><td class="{"struck" if d["status"] == "Superseded" else ""}">{ui.e(d["action"])}</td>'
                              f'<td>{ui.badge(d["status"])}</td><td>{ui.e(d.get("decided_by") or T("system"))}</td><td>{ui.hhmmss(d.get("decided_at"))}</td>'
                              f'<td class="subtle">{ui.e(d.get("note") or "-")}</td></tr>' for d in hist[:30])
                    + "</table>", unsafe_allow_html=True)

ui.section("Ask the agents", "pull channel: ask in your own words, Claude calls the agents as tools")
st.page_link("views/ask_agents.py", label=T("Open the chat: ask about silos, ships, weather, maintenance or the plan"), icon=":material/forum:")
