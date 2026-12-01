"""Push channel in the dashboard: alarm toasts on every page and the alarm card with the agents' answer."""
import streamlit as st

import ui
from i18n import T
from client import get, post


def rp(v):
    return f"Rp {v / 1e9:,.2f} B" if v >= 1e9 else f"Rp {v / 1e6:,.0f} M"


@st.fragment(run_every=4)
def watch():
    """Pops a toast the moment a new alarm arrives, on whatever page the user is on. Nobody has to ask."""
    data = get("orchestrator", "/alarms") or {}
    seen = st.session_state.setdefault("alarms_seen", set())
    for a in reversed(data.get("alarms", [])):
        if a["id"] not in seen:
            seen.add(a["id"])
            if len(seen) > 1 or st.session_state.get("alarms_primed"):
                rec = a.get("recommendation")
                st.toast(f"**ALARM** {a['title']}" + (f"  \n{T('Agents recommend')} {rec['vessel']}, ETA {rec['arrival_hours'] / 24:.1f} d"
                                                      + (f"  \n**{T('Late: mitigation required')}**" if rec_late(rec) else "") if rec else ""),
                         icon=":material/notifications_active:", duration="long")
    st.session_state["alarms_primed"] = True


def rec_late(rec):
    if not rec:
        return False
    if rec.get("late") is not None:
        return bool(rec["late"])
    s = rec.get("slack_hours")
    return s < 0 if s is not None else rec["arrival_hours"] / 24 > rec["stockout_days"]


def card(a):
    """The alarm as the agents answered it: trigger, recommendation, ships with distance, gap and money."""
    rec, gap, eco = a.get("recommendation"), a.get("gap"), a.get("economics")
    late = rec_late(rec)
    sev = "critical" if a["severity"] == "critical" or late else ""
    slack = (rec or {}).get("slack_hours")
    late_line = (f'<br><span class="late">{T("Late: mitigation required")}'
                 + (f" ({-slack:.0f} h {T('after stock-out')})" if slack is not None else "") + "</span>") if late else ""
    st.markdown(f'<div class="notice {sev}"><span class="t">ALARM {ui.e(a.get("clock") or ui.hhmmss(a.get("ts")))} · {ui.e(a.get("channel") or "")}</span><br>'
                f'<b>{ui.e(a["title"])}</b>'
                + (f'<br>{T("Agents recommend")} <b>{ui.e(rec["vessel"])}</b>: {rec["quantity_ton"]:,} t, ETA {rec["arrival_hours"] / 24:.1f} {T("days")} '
                   f'({T("stock lasts")} {rec["stockout_days"]} {T("days")})' if rec else "<br>" + T("No eligible vessel: escalate to Shipping"))
                + late_line + "</div>", unsafe_allow_html=True)
    c1, c2 = st.columns([3, 2])
    with c1:
        if a.get("candidates"):
            # ponytail: no expander here, card() is itself rendered inside expanders and Streamlit forbids nesting them
            st.caption(T("Available vessels found by the Fleet Tracking Agent (distance: vessel -> factory load port -> plant)"))
            st.dataframe([{"Vessel": c["vessel"], "Status": c["status"], "To factory (nm)": c["to_factory_nm"],
                           f"Factory to {a['plant_id']} (nm)": c["factory_to_plant_nm"], "Total (nm)": c["total_nm"],
                           "Arrival (days)": round(c["arrival_hours"] / 24, 1), "Capacity (t)": c["capacity_ton"],
                           "Failure risk 14 d": f"{c['failure_risk']:.0%}", "Wave on route (m)": c["wave_m"]} for c in a["candidates"][:5]],
                         hide_index=True, use_container_width=True)
    with c2:
        if gap:
            st.markdown(f'<div class="notice{" critical" if late else ""}"><span class="t">{T("Mitigation options") if late else T("Gap before arrival")}</span><br>{gap["hours"]:.0f} h {T("without stock")}, '
                        f'{T("short")} ~{gap["shortage_ton"]:,} t.<br>' + "<br>".join(f"• {ui.e(o)}" for o in gap["options"]) + "</div>",
                        unsafe_allow_html=True)
        if eco:
            st.markdown(f'<div class="notice info"><span class="t">{T("Money at stake (illustrative)")}</span><br>{T("Voyage cost")} {rp(eco["voyage_cost_rp"])} · '
                        f'{T("margin protected")} {rp(eco["margin_protected_rp"])}<div class="subtle">{ui.e(eco["basis"])}</div></div>', unsafe_allow_html=True)
    b1, b2 = st.columns([1, 4])
    if not a["acknowledged"] and b1.button(T("Acknowledge"), key=f"ack-{a['id']}"):
        post("orchestrator", f"/alarms/{a['id']}/ack")
        st.rerun()
    b2.caption(T("Approve or reject the dispatch in the Approval box of the docket (last box). The clock waits for a person."))


def panel():
    data = get("orchestrator", "/alarms") or {}
    open_ = [a for a in data.get("alarms", []) if not a["acknowledged"]]
    if not open_:
        return
    ui.section("Alarms", T("event-driven: the agents already did the work, nobody had to ask")
               + ("" if data.get("telegram") else " · " + T("Telegram not configured (set TELEGRAM_TOKEN and TELEGRAM_USERID in .env)")))
    card(open_[0])
    if len(open_) > 1:
        with st.expander(f"{len(open_) - 1} {T('older alarm(s)')}"):
            for a in open_[1:]:
                card(a)
