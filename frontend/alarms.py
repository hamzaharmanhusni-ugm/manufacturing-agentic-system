"""Push channel in the dashboard: alarm toasts on every page and the alarm card with the agents' answer."""
import streamlit as st

import docket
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
                # Compact: the title and one line; the mitigation list lives in the Approval box.
                st.toast(f"**{T('Alarm')}** {a['title']}" + (f"  \n{T('Agents recommend')} {rec['vessel']}, ETA {rec['arrival_hours'] / 24:.1f} d"
                                                      + (f" ({T('late')})" if rec_late(rec) else "") if rec else ""),
                         icon=":material/notifications_active:", duration="long")
    st.session_state["alarms_primed"] = True


def rec_late(rec):
    if not rec:
        return False
    if rec.get("late") is not None:
        return bool(rec["late"])
    s = rec.get("slack_hours")
    return s < 0 if s is not None else rec["arrival_hours"] / 24 > rec["stockout_days"]


def short_title(a):
    """'Low stock PP C PCC: silo at 20%, ...' -> 'Low stock PP C PCC'."""
    return str(a.get("title") or "").split(":")[0]


def channel_pill(data):
    return docket.pill(T("Telegram + in-app") if data.get("telegram") else T("In-app only"))


def card(a, mitigation=True):
    """The alarm as the agents answered it: one red card, then the ships and the money.
    mitigation=False when the Approval box on the same page already lists the options."""
    rec, gap, eco = a.get("recommendation"), a.get("gap"), a.get("economics")
    late = rec_late(rec)
    sev = "critical" if a["severity"] == "critical" or late else ""
    slack = (rec or {}).get("slack_hours")
    late_line = (" " + docket.pill(T("Late"), "fail") + (f' <span class="subtle">{-slack:.0f} h {T("after stock-out")}</span>' if slack is not None else "")) if late else ""
    st.markdown(f'<div class="notice {sev}"><span class="t">{T("Alarm")} {ui.e(a.get("clock") or ui.hhmmss(a.get("ts")))}</span><br>'
                f'<b>{ui.e(a["title"])}</b>'
                + (f'<br>{T("Agents recommend")} <b>{ui.e(rec["vessel"])}</b>: {rec["quantity_ton"]:,} t, ETA {rec["arrival_hours"] / 24:.1f} {T("days")} '
                   f'({T("stock lasts")} {rec["stockout_days"]} {T("days")})' if rec else "<br>" + T("No eligible vessel: escalate to Shipping"))
                + late_line + "</div>", unsafe_allow_html=True)
    if a.get("candidates"):
        # ponytail: no expander here, card() is itself rendered inside expanders and Streamlit forbids nesting them
        cands = a["candidates"][:5]
        via = any(c.get("to_factory_nm") for c in cands)  # the leg to the factory is all zero when every ship is berthed there
        st.caption(T("Available vessels found by the Fleet Tracking Agent"))
        st.dataframe([{"Vessel": c["vessel"], "Status": c["status"], **({"To factory (nm)": c["to_factory_nm"]} if via else {}),
                       "Distance (nm)": c["total_nm"], "Arrival (days)": round(c["arrival_hours"] / 24, 1), "Capacity (t)": c["capacity_ton"],
                       "Failure risk": f"{c['failure_risk']:.0%}", "Wave (m)": c["wave_m"]} for c in cands],
                     hide_index=True, use_container_width=True)
    if gap and mitigation:
        st.markdown(f'<div class="notice info"><span class="t">{T("Gap before arrival")}</span><br>{gap["hours"]:.0f} h {T("without stock")}, '
                    f'{T("short")} ~{gap["shortage_ton"]:,} t.<br>' + "<br>".join(f"&bull; {ui.e(o)}" for o in gap["options"]) + "</div>",
                    unsafe_allow_html=True)
    if eco:
        st.markdown(f'<div class="subtle" style="margin:-4px 0 8px">{T("Money at stake (illustrative)")}: {T("voyage cost")} {rp(eco["voyage_cost_rp"])} &middot; '
                    f'{T("margin protected")} {rp(eco["margin_protected_rp"])}</div>', unsafe_allow_html=True)
    b1, b2 = st.columns([1, 4], vertical_alignment="center")
    if not a["acknowledged"] and b1.button(T("Acknowledge"), key=f"ack-{a['id']}"):
        post("orchestrator", f"/alarms/{a['id']}/ack")
        st.rerun()
    b2.caption(T("Approve or reject the dispatch in the Approval box of the docket (last box). The clock waits for a person."))


def panel():
    data = get("orchestrator", "/alarms") or {}
    open_ = [a for a in data.get("alarms", []) if not a["acknowledged"]]
    if not open_:
        return
    ui.section("Alarms", T("the agents already did the work, nobody had to ask") + " &nbsp;" + channel_pill(data))
    card(open_[0], mitigation=False)
    if len(open_) > 1:
        with st.expander(f"{len(open_) - 1} {T('older alarm(s)')}"):
            for a in open_[1:]:
                card(a, mitigation=False)
