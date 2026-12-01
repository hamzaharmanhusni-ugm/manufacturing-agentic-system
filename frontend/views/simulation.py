"""Event-driven Simulation Center: trigger scenarios, watch agents execute, see the 7-part result."""
import time

import pandas as pd
import plotly.express as px
import streamlit as st

import charts
import docket
import ui
from i18n import T
from client import get, post, role
from shared.rbac import can

ui.guard("global")
ui.header("Simulation Center", "Trigger an event and watch the Orchestrator dispatch agents across enterprises")

scen = get("orchestrator", "/scenarios") or []
allowed = can(role(), "simulate")
SHORT = {"normal": "1 · Normal", "low_stock": "2 · Low stock PP C", "demand_surge": "3 · Demand surge PP F",
         "shipping_disruption": "4 · Vessel delay (replan)", "weather": "5 · Weather", "supplier": "6 · Supplier disruption"}
by_title = {T(SHORT.get(s["key"], s["title"])): s for s in scen}
title_of = {s["key"]: t for t, s in by_title.items()}

# The docket below shows the latest run (it may have been started on another page). Default the selector to that run's
# scenario so the two never disagree. The same run object feeds the docket below: one fetch, not two.
rid = st.session_state.get("run_id") or ((get("orchestrator", "/runs") or [{}])[0].get("id"))
run = get("orchestrator", f"/runs/{rid}") if rid else None
default = title_of.get((run or {}).get("scenario"), list(by_title)[0] if by_title else None)

st.markdown('<style>.sim-now{background:var(--stock);border-radius:var(--r);box-shadow:var(--sh);padding:14px 18px;margin:4px 0 14px;'
            'display:flex;flex-wrap:wrap;gap:6px 18px;align-items:baseline;justify-content:space-between}'
            '.sim-now .h{font-size:1.1rem;font-weight:650;color:var(--ink);display:flex;gap:10px;align-items:baseline}'
            '.sim-now .mk{width:10px;height:10px;flex:0 0 auto}'
            '.sim-ev{font-size:.9rem;color:var(--ink2);line-height:1.5;max-width:75ch}.sim-ev b{color:var(--ink)}'
            'table.rt td.w{white-space:normal;min-width:0}</style>', unsafe_allow_html=True)

# 1. Pick a scenario ---------------------------------------------------------------------------
ui.section("Choose an event", "six prepared scenarios; each run opens a new dispatch docket")
with st.container(border=True):
    pick = st.pills(T("Scenario"), list(by_title), default=default, label_visibility="collapsed")
    sel = by_title.get(pick) or (scen[0] if scen else None)
    if not sel:
        st.stop()
    c1, c2, c3 = st.columns([3, 1, 1], vertical_alignment="center", gap="medium")
    tags = "".join(f" <span class='tag'>{ui.e(t)}</span>" for t in ([T("adaptive replanning")] if sel["replan"] else [])
                   + [f"+ {ui.e(e)} agent" for e in sel["extensions"]])
    c1.markdown(f"<div class='sim-ev'><b>{T('Event')}:</b> {ui.e(T(sel['event']))}<br>{ui.e(T(sel['description']))}{tags}</div>",
                unsafe_allow_html=True)
    if c2.button(":material/play_arrow: " + T("Run scenario"), type="primary", disabled=not allowed, use_container_width=True):
        try:
            st.session_state.run_id = rid = post("orchestrator", f"/scenarios/{sel['key']}/run", {"role": role()})["run_id"]
            run = get("orchestrator", f"/runs/{rid}")
        except RuntimeError as e:
            st.error(str(e))
    if c3.button(":material/restart_alt: " + T("Reset ecosystem"), disabled=not allowed, use_container_width=True,
                 help=T("Restore all four enterprises to the initial synthetic data")):
        with st.spinner(T("Regenerating every enterprise store from seed")):
            post("orchestrator", "/reset", {"role": role()})
        st.session_state.pop("run_id", None)
        st.toast(T("Ecosystem reset to the initial condition"))
        run = None
    if not allowed:
        st.caption(T("Your role cannot trigger simulations."))


def kpi_rows(before, after):
    keys = [("avg_days_of_cover", "Avg days of cover"), ("stockout_events", "Stock-out risk series"), ("on_time_delivery", "On-time delivery"),
            ("vessels_delayed", "Vessels delayed"), ("low_stock_series", "Low-stock series"), ("pending_decisions", "Pending decisions"),
            ("replanning_events", "Replanning events"), ("min_material_coverage", "Min material coverage"), ("regions_below_safety", "Regions below safety")]
    return [(T(lbl), before.get(k), after.get(k)) for k, lbl in keys]


def txt(v):
    if v is None:
        return "-"
    if isinstance(v, dict):  # {'rank': 1, 'stockout_days': 2.1} -> 'rank 1, stockout days 2.1'
        return ", ".join(f"{str(k).replace('_', ' ')} {txt(x)}" for k, x in v.items())
    if isinstance(v, list):
        return "; ".join(txt(x) for x in v)
    return str(v)


def table(head, rows, num=(), wrap=()):
    """A ruled HTML table like the docket's: no clipped cells, long text wraps."""
    th = "".join(f'<th class="{"n" if i in num else ""}">{ui.e(h)}</th>' for i, h in enumerate(head))
    tr = "".join("<tr>" + "".join(f'<td class="{"n" if i in num else ""}{" w" if i in wrap else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>"
                 for r in rows)
    return f'<table class="rt"><tr>{th}</tr>{tr}</table>'


if not run:
    st.info(T("Choose a scenario above and press Run scenario. The agent workflow, the recommendation and the KPI impact appear here."))
    st.stop()

# One sentence first: which run is on screen and where it stands.
run_label = title_of.get(run.get("scenario")) or run.get("title", "")
tone = {"Completed": "ok", "Running": "run", "Failed": "fail"}.get(run["status"], "appr")
n_dec = len(run.get("decisions") or [])
state = {"Running": T("the agents are working"), "Failed": T("the run failed"),
         "Completed": f'{n_dec} {T("dispatch decision(s) wait in the Approval box")}' if n_dec else T("no dispatch needed")}.get(run["status"], ui.e(run["status"]))
st.markdown(f'<div class="sim-now"><span class="h"><span class="mk m-{tone}"></span><span>{T("Displayed run")}: {ui.e(run_label)}, {state}.</span></span>'
            f'<span class="subtle">{ui.e(run["id"])} &middot; {T("started")} {ui.hhmmss(run.get("started"))}</span></div>', unsafe_allow_html=True)
if run.get("scenario") != sel["key"]:
    st.warning(T("The selected scenario has not been run yet. The docket below still shows the previous run. Press Run scenario to replace it."))

# 2. The run as a dispatch docket ------------------------------------------------------------
segs = ui.segments(run["steps"])
if len(segs) > 1:
    with st.expander(T("Original planning cycle, before the disruption")):
        st.markdown(ui.pipeline(segs[0]), unsafe_allow_html=True)
        if run.get("previous_plan"):
            st.markdown(docket.plan_table(run["previous_plan"]), unsafe_allow_html=True)
docket.render(run, key="sim")

steps = [s for s in run["steps"] if s.get("started")]
if steps:
    with st.expander(T("Timeline: when each agent ran (parallel overlap)"), expanded=run["status"] == "Running"):
        d = pd.DataFrame([{"Agent": s["agent"], "Start": pd.to_datetime(s["started"]), "End": pd.to_datetime(s.get("ended") or s["started"]) + pd.Timedelta(milliseconds=300),
                           "Status": s["status"]} for s in steps])
        fig = px.timeline(d, x_start="Start", x_end="End", y="Agent", color="Status", height=280,
                          color_discrete_map=charts.PALETTE)
        fig.update_yaxes(autorange="reversed", title=None)
        charts.show(charts.apply(fig, height=280))

if run["status"] == "Running":
    time.sleep(1.0)
    st.rerun()

if run["status"] == "Failed":
    st.error(run.get("error"))

# 3. The seven-part result -------------------------------------------------------------------
ui.section("Scenario analysis", "from the initial condition to the KPI impact, in the order the system worked")
tabs = st.tabs([T("1 Initial condition"), T("2 Event"), T("3 Agents"), T("4 Reasoning"), T("5 Decision"), T("6 Dashboard changes"), T("7 KPI impact")])
with tabs[0]:
    b = run.get("kpi_before", {})
    ui.kpis([(T("Avg days of cover"), ui.fmt(b.get("avg_days_of_cover"), 2), T("across all plant series")),
             (T("Stock-out risk"), b.get("stockout_events"), T("series below the next delivery")),
             (T("On-time"), ui.fmt(b.get("on_time_delivery"), 1, True), T("deliveries on schedule")),
             (T("Vessels delayed"), b.get("vessels_delayed"), T("behind planned arrival"))])
    lp = (run.get("dashboards_before") or {}).get("load_port", {})
    stock = ", ".join(f"{x['cement_type']} {x['available_ton']:,.0f} t" for x in lp.get("stock", []))
    st.caption(f"{T('Load port stock')}: {stock or '-'} · {T('production capacity factor')} {txt(lp.get('production_capacity_factor'))}")
with tabs[1]:
    for s in run["steps"]:
        if s["agent"] == "Event Detected":
            st.markdown(f'<div class="notice info"><span class="t">{T("Event received")} {ui.e(s["started"][11:19])}</span><br>'
                        f'{ui.e(s["outputs"].get("event"))}</div>', unsafe_allow_html=True)
with tabs[2]:
    st.caption(T("Every agent's log, inputs and outputs, in the order they ran."))
    # A replanned run has two cycles: show them side by side instead of one long column of 20 rows.
    cyc = st.columns(len(segs), gap="medium") if len(segs) > 1 else [st.container()]
    for ci, (col, seg) in enumerate(zip(cyc, segs)):
        with col:
            if len(segs) > 1:
                st.markdown(f'<div style="font-weight:650;margin:2px 0 6px">{T("First planning cycle") if ci == 0 else T("Replanning cycle")}</div>',
                            unsafe_allow_html=True)
            for s in seg:
                with st.expander(f"{s['agent']} · {s['enterprise']} · {T(s['status'])} · {s.get('duration_ms', 0):,.0f} ms"):
                    for line in s.get("log", []):
                        st.markdown(f"- {line}")
                    if s.get("inputs"):
                        st.caption(T("Inputs"))
                        st.json(s["inputs"], expanded=False)
                    if s.get("outputs"):
                        st.caption(T("Outputs"))
                        st.json(s["outputs"], expanded=False)
with tabs[3]:
    r1, r2 = st.columns([1, 1], gap="large") if run.get("negotiation") else (st.container(), None)
    with r1:
        if run.get("narrative"):
            st.markdown(f'<div style="font-weight:650;margin:4px 0 6px">{T("Narrator Agent")} <span class="subtle">({T("explains computed facts only")})</span></div>',
                        unsafe_allow_html=True)
            st.info(run["narrative"])
        if run.get("excluded"):
            ex = pd.DataFrame(run["excluded"]).drop_duplicates(["vessel", "reason"])
            with st.expander(f"{T('Vessels excluded by hard rules')} ({len(ex)})"):
                st.markdown(table([T("Vessel"), T("Reason")], [(f"<b>{ui.e(r['vessel'])}</b>", ui.e(r["reason"])) for _, r in ex.iterrows()], wrap=(1,)),
                            unsafe_allow_html=True)
    if r2:
        with r2:
            st.markdown(f'<div style="font-weight:650;margin:4px 0 6px">{T("Negotiation timeline between enterprises")}</div>', unsafe_allow_html=True)
            for n in run["negotiation"]:
                ent = "management" if n["who"] == "Management" else ("shipping" if n["who"].startswith("Shipping") else ("global" if "Planner" in n["who"] else "manufacturer"))
                st.markdown(ui.message_bubble({"ts": n["ts"], "from": n["who"], "to": "Negotiation", "from_enterprise": ent, "to_enterprise": "global",
                                               "type": "negotiation", "content": n["text"]}), unsafe_allow_html=True)
with tabs[4]:
    plan = run.get("plan", [])
    if plan:
        st.markdown(docket.plan_table(plan), unsafe_allow_html=True)
        first = next((p for p in plan if p.get("ranking")), None)
        if first:
            ui.section(f"{T('SAW ship ranking for')} {first['plant_id']}", "normalised criteria x weights; the highest score wins")
            crit = list(first["ranking"][0]["normalized"])
            st.markdown(table([T("Vessel"), "SAW", T("Arrival h"), T("Capacity t"), T("Proven calls"), T("Wave m")] + [f"r {k.replace('_', ' ')}" for k in crit] + [T("Evidence")],
                              [[f"<b>{ui.e(r['vessel'])}</b>", r["saw_score"], r["arrival_hours"], f"{r['capacity_ton']:,}", r["proven_calls"], r["wave_m"]]
                               + [f"{r['normalized'][k]:.3f}" for k in crit] + [ui.e(r["evidence"])] for r in first["ranking"]],
                              num=tuple(range(1, 6 + len(crit))), wrap=(6 + len(crit),)), unsafe_allow_html=True)
    if run.get("comparison"):
        ui.section("Original vs adaptive plan", "rows marked changed were replanned after the disruption")
        cmp_ = pd.DataFrame(run["comparison"]).fillna("-")
        st.markdown(table([str(c).replace("_", " ").capitalize() for c in cmp_.columns], [[ui.e({"True": T("Yes"), "False": T("No")}.get(str(x), txt(x))) for x in r] for r in cmp_.itertuples(index=False)],
                          wrap=(len(cmp_.columns) - 1,)), unsafe_allow_html=True)
    st.markdown(f'<div class="subtle" style="margin-top:10px">{T("Decisions created")}: {ui.e(", ".join(run.get("decisions", [])) or T("none"))}. '
                f'{T("Approve or reject them in the Approval box of the docket above.")}</div>', unsafe_allow_html=True)
with tabs[5]:
    b, a = run.get("dashboards_before") or {}, run.get("dashboards_after") or {}
    rows = []
    for pid, v in (a.get("manufacturer") or {}).items():
        o = (b.get("manufacturer") or {}).get(pid, {})
        if o != v:
            rows.append((T("Manufacturer"), pid, f"rank {o.get('rank')}, stock-out {o.get('stockout_days')} d" if o else "-",
                         f"rank {v['rank']}, stock-out {v['stockout_days']} d"))
    for vs, v in (a.get("shipping") or {}).items():
        o = (b.get("shipping") or {}).get(vs, {})
        if o != v:
            rows.append((T("Shipping"), vs, txt(o or None), txt(v)))
    for k2 in ("supplier", "distribution"):
        for item, v in (a.get(k2) or {}).items():
            o = (b.get(k2) or {}).get(item)
            if o != v:
                rows.append((T(k2.title()), item, txt(o), txt(v)))
    if a.get("load_port") != b.get("load_port"):
        rows.append((T("Manufacturer"), T("Load port"), txt(b.get("load_port")), txt(a.get("load_port"))))
    if rows:
        st.markdown(table([T("Dashboard"), T("Item"), T("Before"), T("After")], [[ui.e(x) for x in r] for r in rows], wrap=(2, 3)), unsafe_allow_html=True)
    else:
        st.caption(T("No dashboard values changed."))
with tabs[6]:
    if run.get("kpi_after"):
        rows = kpi_rows(run.get("kpi_before", {}), run["kpi_after"])
        k1, k2 = st.columns([1.4, 1], gap="large")
        moved = [lbl for lbl, x, y in rows if x != y]
        k2.markdown(f'<div class="notice info"><span class="t">{T("What changed")}</span><br>'
                    + (ui.e(", ".join(moved)) if moved else T("No KPI moved in this run.")) + "<br><span class='subtle'>"
                    + T("Approving decisions in the Approval box changes KPIs further (incoming deliveries extend days of cover).") + "</span></div>",
                    unsafe_allow_html=True)
        k1.markdown(table([T("KPI"), T("Before"), T("After")],
                          [(ui.e(lbl), "-" if x is None else x, f"<b>{'-' if y is None else y}</b>" if x != y else ("-" if y is None else y)) for lbl, x, y in rows],
                          num=(1, 2)), unsafe_allow_html=True)
