"""The dispatch docket: one orchestration run as a ruled form that agents fill and a person stamps.

Box 1 event · then one box per parallel agent · Dispatch plan · Narrator remarks · Approval box (the last box).
Box numbers shift when extension agents join, so other pages refer to the "Approval box" by name, never by number."""
import streamlit as st

import ui
from i18n import T
from client import get, post, role
from shared.rbac import can

WORKERS = ["Stock Monitoring Agent", "ML Forecasting Agent", "Fleet Tracking Agent", "Voyage Weather Agent", "Demand & Priority Agent",
           "Distribution Agent (extension)", "Procurement Agent (extension)"]
SHORT = {"Stock Monitoring Agent": "Stock Monitoring", "ML Forecasting Agent": "ML Forecasting", "Fleet Tracking Agent": "Fleet Tracking",
         "Voyage Weather Agent": "Voyage Weather",
         "Demand & Priority Agent": "Demand & Priority", "Distribution Agent (extension)": "Distribution (ext.)",
         "Procurement Agent (extension)": "Procurement (ext.)"}
HOST = {"Stock Monitoring Agent": "manufacturer", "ML Forecasting Agent": "manufacturer", "Fleet Tracking Agent": "shipping",
        "Voyage Weather Agent": "shipping",
        "Demand & Priority Agent": "manufacturer", "Distribution Agent (extension)": "distribution", "Procurement Agent (extension)": "supplier"}


def _summary(agent, s):
    """Two or three facts per box, read from the agent's own output (never invented)."""
    o = s.get("outputs") or {}
    try:
        if agent == "Stock Monitoring Agent":
            ser = sorted(o.get("series", []), key=lambda x: x["stockout_days"])[:2]
            out = [f"{x['plant_id']} {x['cement_type']}: stock-out in <b>{x['stockout_days']} d</b>, cover {x['days_of_cover']} d" for x in ser]
            ev = o.get("low_stock_events", [])
            return out + ([f"<b>{len(ev)}</b> new low-stock event(s)"] if ev else ["No new low-stock event"])
        if agent == "ML Forecasting Agent":
            m = o.get("metrics", {})
            top = sorted(o.get("summary_14d", []), key=lambda x: -x["p50"])[:1]
            return [f"14-day P50 for {len(o.get('summary_14d', []))} series"] + \
                   [f"Largest: {t['plant_id']} {t['cement_type']} <b>{t['p50']:,.0f} t</b> ({t['p10']:,.0f} to {t['p90']:,.0f})" for t in top] + \
                   [f"WAPE {m.get('wape_champion')} LightGBM vs {m.get('wape_challenger')} TFT sim"]
        if agent == "Fleet Tracking Agent":
            fl = o.get("fleet", [])
            avail = sum(1 for v in fl if v.get("available_in_h") is not None and not v.get("assigned_plant"))
            nsa = o.get("sailing_not_advised", [])
            return [f"<b>{avail}</b> of {len(fl)} vessels available", f"Sailing not advised: <b>{', '.join(nsa) or 'none'}</b>",
                    f"High failure risk: {', '.join(o.get('high_failure_risk', [])) or 'none'}"]
        if agent == "Voyage Weather Agent":
            pl = o.get("plants", {})
            rough = o.get("rough_now", [])
            src = "live Open-Meteo" if "Open-Meteo" in (o.get("source") or "") else "synthetic"
            calm = sum(1 for ws in pl.values() if ws and ws[0]["risk"] == "low")
            return [f"Forecast: <b>{src}</b>, {len(pl)} routes, 72 h", f"Calm routes now: <b>{calm}</b> of {len(pl)}",
                    f"Rough or not advised: {', '.join(rough) or 'none'}"]
        if agent == "Demand & Priority Agent":
            r = o.get("ranking", [])[:3]
            return [f"#{x['rank']} {x['plant_id']} score <b>{x['priority_score']}</b>" for x in r]
        if agent.startswith("Distribution"):
            r = o.get("regions_at_risk", [])
            return [f"<b>{len(r)}</b> region(s) at risk"] + [f"{x['region']}: {x['open_order_ton']} t open" for x in r[:2]]
        if agent.startswith("Procurement"):
            imp = o.get("production_impact")
            return ([f"<b>{imp['material']}</b> short: production x{imp['production_capacity_factor']}"] if imp else ["No production impact"]) + \
                   [f"Alternative for {a['material']}: {', '.join(a['recommended_alternative']) or 'none'}" for a in o.get("alternatives", [])[:1]]
    except (KeyError, TypeError):
        pass
    return [ui.e(x) for x in (s.get("log") or [])[-2:]]


def html_text(fragment):
    """Plain text of a small HTML fragment, for hover titles."""
    import re
    return re.sub(r"<[^>]+>", "", str(fragment)).replace("&amp;", "&")


def _box(no, title, enterprise, status, body_lines, sig, live=False, empty=False, cls_extra=""):
    cls = "box" + (" live" if live else "") + (" empty" if empty else "") + (f" {cls_extra}" if cls_extra else "")
    body = "<ul>" + "".join(f'<li title="{ui.e(html_text(line))}">{line}</li>' for line in body_lines) + "</ul>" if body_lines else ""
    return (f'<div class="{cls}"><div class="bh"><div class="top"><span class="bt"><span class="bn">{T("Box")} {no}</span> {ui.e(title)}</span>'
            f'{ui.chip(enterprise)}</div><div>{ui.badge(status)}</div></div>'
            f'<div class="body">{body}</div><div class="sig">{sig}</div></div>')


def _sig(s):
    if not s or s.get("status") in (None, "Running"):
        return "<span>Awaiting signature</span>"
    return (f'<span title="Signed by {ui.e(s["agent"])}"><i>Signed</i> {ui.hhmmss(s.get("ended"))} &middot; {s.get("duration_ms", 0):,.0f} ms</span>')


def eta_h(x):
    """One arrival figure everywhere: eta_h (loading + weather) when the backend sends it, else the model ETA."""
    return x.get("eta_h") if x.get("eta_h") is not None else x.get("arrival_hours")


def is_late(x, stockout_days=None):
    if x.get("late") is not None:
        return bool(x["late"])
    if x.get("slack_hours") is not None:
        return x["slack_hours"] < 0
    eta, sd = eta_h(x), stockout_days if stockout_days is not None else x.get("stockout_days")
    return bool(eta and sd is not None and eta / 24 > sd)


def chosen_by(x):
    """Why this vessel: the SAW score, or plainly 'fastest' when no vessel arrives before the stock-out."""
    if str(x.get("basis") or "").startswith("fastest"):
        return T("chosen: fastest, none arrives in time")
    return f"SAW {x.get('saw_score', '-')}" if x.get("saw_score") is not None else "-"


def pill(text, tone="idle", title=""):
    """Dot pill with free text (ui.badge only colours known statuses). tone: ok | wait | fail | appr | run | idle."""
    t = f' title="{ui.e(title)}"' if title else ""
    return f'<span class="st s-{tone}"{t}><span class="mk m-{tone}"></span>{ui.e(text)}</span>'


def nb(x):
    """Keep id, number and unit on one line: 'PP C', '-20 h', '1.9 d' never break."""
    return str(x).replace(" ", "\u00a0")


def sensitivity_tag(x):
    """Only a sensitive ranking earns a mark; a stable one is the normal case and stays quiet."""
    s = x.get("sensitivity") or {}
    if not s or s.get("stable"):
        return ""
    return " " + pill(T("Sensitive"), "wait", s.get("note", ""))


def _notes(p):
    """Short tags in the cell, full text on hover, so rows stay one line high."""
    full, tags = [], []
    if p.get("gap"):
        g = p["gap"]
        tags.append(f"{T('Gap')} {g['hours']:.0f} h")
        full.append(f"Gap {g['hours']:.0f} h, ~{g['shortage_ton']:,} t short: " + "; ".join(g.get("options") or []))
    dep = p.get("departure") or {}
    if dep.get("wait_for_weather_h"):
        tags.append(f"{T('Weather wait')} {dep['wait_for_weather_h']:.0f} h")
    if dep.get("advice"):
        full.append("Weather: " + dep["advice"])
    warns = p.get("warnings") or ([p["warning"]] if p.get("warning") else [])
    if warns:
        tags.append(f"{len(warns)} {T('warning(s)')}")
        full += warns
    return f'<span title="{ui.e(chr(10).join(full))}">{ui.e(" · ".join(tags)) or "-"}</span>'


def plan_table(plan, comparison=None, acknowledged=False):
    changed = {c["plant_id"] for c in (comparison or []) if c.get("changed")} if not acknowledged else set()
    was = {c["plant_id"]: c.get("original_vessel") for c in (comparison or [])}
    rows = []
    for p in plan:
        pr = p["priority"]
        v = p.get("vessel")
        eta = eta_h(p)
        late = bool(v) and is_late(p, pr["stockout_days"])
        prev = f' <span class="struck">{ui.e(was[p["plant_id"]])}</span>' if p["plant_id"] in changed and was.get(p["plant_id"]) else ""
        rng = p.get("arrival_range_hours")
        arr_txt = (f"{eta / 24:.1f} d" if eta else "-") + (f" ±{rng} h" if rng is not None and eta else "")
        slack = p.get("slack_hours")
        eco = p.get("economics") or {}
        cost = f"{eco['voyage_cost_rp'] / 1e6:,.0f}" if eco.get("voyage_cost_rp") is not None else "-"
        kept = f"{eco['margin_protected_rp'] / 1e6:,.0f}" if eco.get("margin_protected_rp") is not None else "-"
        alts = p.get("alternatives") or []
        alt_txt = ", ".join(alts[:2]) + (f" +{len(alts) - 2}" if len(alts) > 2 else "") if alts else "-"
        nw = ' style="white-space:nowrap"'
        qty = f"{p['quantity_ton']:,}" if p.get("quantity_ton") else "-"
        rows.append(f'<tr class="{"chg" if p["plant_id"] in changed else ""}"><td{nw}><b>{nb(p["plant_id"])}</b></td><td class="n">{pr["rank"]}</td>'
                    f'<td class="n">{pr["priority_score"]}</td><td class="n"{nw}>{nb(str(pr["stockout_days"]) + " d")}</td>'
                    f'<td{nw}>{prev} <b>{nb(ui.e(v or T("none eligible")))}</b></td><td class="n"{nw}>{qty}</td>'
                    f'<td class="n {"late" if late else ""}"{nw}>{nb(arr_txt)}</td>'
                    f'<td class="n {"late" if late else ""}"{nw}>{"-" if slack is None else nb(f"{slack:+.0f} h")}</td>'
                    f'<td class="{"late" if late else ""}"{nw}>{nb(ui.e(chosen_by(p))) if v else "-"}</td>'
                    f'<td class="n">{cost}</td><td class="n">{kept}</td>'
                    f'<td{nw} title="{ui.e(", ".join(alts))}">{nb(ui.e(alt_txt))}</td>'
                    f'<td class="subtle" style="white-space:nowrap">{_notes(p)}</td></tr>')
    return (f'<div style="overflow-x:auto"><table class="rt"><tr><th>{T("Plant")}</th><th class="n">{T("Rank")}</th><th class="n">{T("Score")}</th>'
            f'<th class="n">{T("Stock-out")}</th><th>{T("Vessel")}</th><th class="n">{T("Qty t")}</th>'
            f'<th class="n" title="{T("arrival including loading and weather")}">ETA</th>'
            f'<th class="n" title="{T("hours between pessimistic arrival and stock-out")}">{T("Slack")}</th><th>{T("Chosen by")}</th>'
            f'<th class="n" title="{T("illustrative: Rp 150 million per vessel-day")}">{T("Cost Rp M")}</th>'
            f'<th class="n" title="{T("illustrative: Rp 250,000 margin per ton")}">{T("Margin kept Rp M")}</th>'
            f'<th>{T("Alternatives")}</th><th>{T("Notes")}</th></tr>'
            + "".join(rows) + "</table></div>")


def render(run, key="dk"):
    """Draw one run as a docket. Returns nothing; approval buttons act through the orchestrator."""
    seg = (ui.segments(run["steps"]) or [[]])[-1]
    by = {}
    for s in seg:
        by[s["agent"]] = s
    event = next((s for s in seg if s["agent"] == "Event Detected"), None)
    workers = [w for w in WORKERS if w in by or (not w.endswith("(extension)"))]
    running = run["status"] == "Running"
    started, dur = ui.hhmmss(run.get("started")), run.get("duration_s")
    replan = len(ui.segments(run["steps"])) > 1
    par = f"{run['parallel_wall_ms'] / 1000:.1f} s" if run.get("parallel_wall_ms") else "-"
    elapsed = f"{dur} s" if dur else "running"
    st.markdown(f'<div class="dk-head"><div class="no">{ui.e(run["id"])} &middot; {ui.e(run["title"])}</div>'
                f'<div class="meta"><div><span class="lbl">Status</span><b>{ui.badge(run["status"])}</b></div>'
                f'<div><span class="lbl">Opened</span><b>{started}</b></div><div><span class="lbl">Elapsed</span><b>{elapsed}</b></div>'
                f'<div><span class="lbl">Parallel agents</span><b>{par}</b></div>'
                f'<div><span class="lbl">Cycle</span><b>{"replanned" if replan else "single"}</b></div></div></div>', unsafe_allow_html=True)

    # Row 1: event and parallel agents as one ruled row with hairline seams and equal heights.
    live_any = running and any(by.get(w, {}).get("status") == "Running" for w in workers)
    ev_lines = [ui.e(event["outputs"].get("event"))] if event else []
    if replan:
        ev_lines.append("Replanning: the first plan was superseded after the disruption")
    cells = [_box(1, "Event", "global" if not event else event["enterprise"], "Completed" if event else "Idle", ev_lines,
                  f'<span>Received {ui.hhmmss(event["started"]) if event else "-"}</span><span>{len(workers)} agents tasked</span>', empty=not event)]
    for i, w in enumerate(workers):
        s = by.get(w)
        status = s["status"] if s else ("Waiting for response" if running else "Idle")
        cells.append(_box(i + 2, SHORT[w], HOST[w], status,
                          _summary(w, s) if s and s.get("outputs") else ([] if not s else [ui.e(x) for x in s.get("log", [])]),
                          _sig(s), live=bool(s and s["status"] == "Running"), empty=not s))
    # 6 boxes fill 3 columns, 8 fill 4; with 7 the Event box takes two rows so no empty slot is left at the end.
    n = len(workers) + 1
    ncol = 3 if n in (3, 6, 9) else 4
    if n % ncol == ncol - 1:
        cells[0] = cells[0].replace('<div class="box', '<div style="grid-row:span 2" class="box', 1)
    st.markdown(f'<div class="dk-row{" dim" if live_any else ""}" style="grid-template-columns:repeat({ncol}, 1fr)">'
                + "".join(cells) + "</div>"
                + f'<div class="dk-note">{T("Boxes 2 to {n} are filled at the same time, each by an agent inside its own enterprise API.").format(n=n)}</div>',
                unsafe_allow_html=True)

    # Row 2: the plan across the full width, so all thirteen columns show without scrolling.
    planner, narr = by.get("Dispatch Planner Agent"), by.get("Narrator Agent")
    ack_key = f"ack-{run['id']}"
    body = plan_table(run["plan"], run.get("comparison"), st.session_state.get(ack_key)) if run.get("plan") else ""
    st.markdown(f'<div class="box{" live" if planner and planner["status"] == "Running" else ""}{" empty" if not run.get("plan") else ""}">'
                f'<div class="bh"><div class="top"><span class="bt"><span class="bn">{T("Box")} {len(workers) + 2}</span> {T("Dispatch plan")}</span>{ui.chip("global")}</div>'
                f'<div>{ui.badge(planner["status"] if planner else "Idle")}</div></div>'
                f'<div class="body">{body or T("The Dispatch Planner writes here once all agents have signed.")}</div>'
                f'<div class="sig">{_sig(planner)}<span>{T("SAW weights")} 0.35 / 0.20 / 0.20 / 0.15 / 0.10 &middot; {T("greedy, one vessel per plant")}</span></div></div>',
                unsafe_allow_html=True)
    if run.get("comparison") and any(c["changed"] for c in run["comparison"]) and not st.session_state.get(ack_key):
        if st.button(T("Acknowledge plan changes"), key=f"{key}-ack-{run['id']}", help=T("Highlighted rows changed after the disruption")):
            st.session_state[ack_key] = True
            st.rerun()

    # Row 3: the Narrator's short remarks beside the Approval box; decisions sit side by side, so neither column towers.
    c6, c7 = st.columns([1, 2], gap="small")
    with c6:
        text = run.get("narrative") or ""
        # One short line per dispatch; the Narrator's full text stays in the message log and the hover title.
        # Ink text for every line; a late arrival gets a small red badge instead of a whole red bullet.
        parts = [ui.e(f"{p['vessel']} to {p['plant_id']}: {p['quantity_ton']:,} t, ETA {eta_h(p) / 24:.1f} d"
                      + (f" (±{p['arrival_range_hours']} h)" if p.get("arrival_range_hours") is not None else ""))
                 + (" " + pill(T("Late"), "fail", T("arrives after stock-out")) if is_late(p, p["priority"]["stockout_days"]) else "")
                 for p in run.get("plan", []) if p.get("vessel") and eta_h(p)] if narr and narr.get("status") == "Completed" else []
        src = (narr or {}).get("outputs", {}).get("source", "template")
        st.markdown(_box(len(workers) + 3, T("Narrator remarks"), "global", narr["status"] if narr else "Idle",
                         parts, f'<span title="{ui.e(" ".join(str(text).split()))}">{T("Full narration in the message log")} &middot; {T("source")}: {ui.e(src)}</span>' + _sig(narr),
                         live=bool(narr and narr["status"] == "Running"), empty=not parts, cls_extra="short"), unsafe_allow_html=True)
    with c7:
        authorisation(run, len(workers) + 4, key)


def authorisation(run, box_no, key):
    decs = [d for d in (get("orchestrator", "/decisions") or []) if d["run_id"] == run["id"]]
    allowed = can(role(), "approve")
    open_ = [d for d in decs if d["status"] == "Requires human approval"]
    pending = len(open_)
    # Only the most urgent open dispatch gets the teal button: one primary action per box.
    first = min(open_, key=lambda d: PRIO.get(d.get("priority"), 9))["id"] if open_ else None
    with st.container(key=f"auth-{key}-{run['id']}"):
        st.markdown(f'<div class="auth-h" style="display:block"><div class="bt"><span class="bn">{T("Box")} {box_no}</span> {T("Approval")}</div>'
                    f'<div class="subtle">{ui.e(role())}{"" if allowed else ", " + T("cannot sign")}'
                    f'{f" &middot; {pending}/{len(decs)} " + T("pending") if decs else ""}</div></div>', unsafe_allow_html=True)
        if run["status"] == "Running":
            st.markdown(f'<div class="subtle">{T("Waiting for the agents to finish.")}</div>', unsafe_allow_html=True)
            return
        if not decs:
            st.markdown(f'<div class="subtle">{T("No dispatch needs a signature for this run.")}</div>', unsafe_allow_html=True)
            return
        # every plan line has its own decision: list them all, two per row so the box stays as wide as it is tall
        cols = st.columns(2, gap="medium") if len(decs) > 1 else [st.container()]
        for i, d in enumerate(decs):
            with cols[i % len(cols)]:
                decision_row(d, key, allowed, primary=d["id"] == first)


PRIO = {"High": 0, "Medium": 1, "Low": 2}


def decision_row(d, key, allowed, primary=False):
    late = is_late(d)
    eta, slack = eta_h(d), d.get("slack_hours")
    facts = [f"{T(d.get('priority') or '-')} {T('priority')}"]
    if eta:
        facts.append(nb(f"ETA {eta / 24:.1f} d ({eta:.0f} h)"))
    if d.get("stockout_days") is not None:
        facts.append(f"{T('stock-out')} {nb(str(d['stockout_days']) + ' d')}")
    if slack is not None:
        facts.append(f'<span class="{"late" if late else ""}">{T("slack")} {nb(f"{slack:+.0f} h")}</span>')
    pending = d["status"] == "Requires human approval"
    mitig = ""
    if late and pending:  # the mitigation lives here, next to the dispatch it qualifies, before the Approve button
        opts = (d.get("gap") or {}).get("options") or []
        mitig = (f'<div style="margin-top:6px">{pill(T("Late"), "fail")} <span class="subtle">'
                 + (f"{-slack:.0f} h {T('after stock-out')}. " if slack is not None else "") + T("Mitigation") + ":</span>"
                 + "".join(f'<div style="padding-left:10px">&bull; {ui.e(o)}</div>' for o in opts) + "</div>")
    st.markdown(f'<div class="auth-row"><b>{ui.e(d["action"])}</b>'
                f'<div class="subtle">{" &middot; ".join(facts)}</div>'
                f'<div class="subtle">{ui.e(chosen_by(d))}{sensitivity_tag(d)}</div>{mitig}</div>', unsafe_allow_html=True)
    if not pending:
        b, c = st.columns([1, 1.35], vertical_alignment="center")
        b.markdown(ui.stamp(d["status"]), unsafe_allow_html=True)
        who = ", ".join(x for x in (d.get("decided_by"), ui.hhmmss(d.get("decided_at")) if d.get("decided_at") else None) if x)
        c.markdown(f'<div class="subtle">{ui.e(who)}' + (f'<br>{T("Reason")}: {ui.e(d["note"])}' if d.get("note") else "") + "</div>",
                   unsafe_allow_html=True)
        return
    b, c = st.columns([1, 1], vertical_alignment="center")
    if b.button(T("Approve"), key=f"{key}-a-{d['id']}", type="primary" if primary else "secondary", disabled=not allowed, use_container_width=True):
        _decide(d["id"], "approve", "")
    with c.popover(T("Reject"), disabled=not allowed, use_container_width=True):
        with st.form(f"{key}-rf-{d['id']}", border=False):
            note = st.text_area(T("Reason for rejection (required)"), key=f"{key}-rn-{d['id']}", height=80,
                                placeholder=T("For example: vessel needed for maintenance; prefer a transfer from another plant"))
            if st.form_submit_button(T("Confirm rejection"), use_container_width=True):
                if len(note.strip()) < 3:
                    st.error(T("Write a reason of at least 3 characters."))
                else:
                    _decide(d["id"], "reject", note.strip())


def _decide(did, verdict, note):
    try:
        post("orchestrator", f"/decisions/{did}/{verdict}", {"role": role(), "note": note})
    except RuntimeError as ex:
        st.error(str(ex))
        return
    st.rerun()
