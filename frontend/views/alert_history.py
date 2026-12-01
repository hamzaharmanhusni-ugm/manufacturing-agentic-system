"""Alert history: every event-driven alarm the agents raised, newest first, whether or not Telegram is configured.
Append-only audit trail: nothing here can be cleared from the dashboard."""
import streamlit as st

import alarms
import docket
import ui
from i18n import T
from client import get

ui.header("Alert history", "Every alarm pushed by the agents, newest first. Alarms are kept here even when Telegram is not configured.")
data = get("orchestrator", "/alarms") or {}
rows = data.get("alarms", [])
decs = {d["id"]: d for d in (get("orchestrator", "/decisions") or [])}
STATUS = {"Requires human approval": "Pending"}
waiting = sum((decs.get(a.get("decision_id")) or {}).get("status") in STATUS for a in rows)
unack = sum(not a["acknowledged"] for a in rows)
late_n = sum(alarms.rec_late(a.get("recommendation")) for a in rows)
ui.kpis([(T("Alarms kept"), len(rows), T("last 50, append-only")),
         (T("Awaiting a decision"), waiting, T("linked dispatch plan not signed yet"), "appr" if waiting else ""),
         (T("Not acknowledged"), unack, T("nobody has confirmed reading it"), "warn" if unack else ""),
         (T("Recommended ship arrives late"), late_n, T("stock runs out before arrival"), "bad" if late_n else "")])
st.markdown(f'<div class="subtle" style="margin:-4px 0 6px">{T("Channel")}: {alarms.channel_pill(data)} &nbsp; {T("Two kinds")}: '
            f'{T("Low stock at a packing plant = ships found + distance + gap")} &middot; {T("Disruption (storm, delay, supplier) = replan")}</div>',
            unsafe_allow_html=True)
ui.section("Alarm log", "newest first; open an alarm to see the agents' answer and what happened next")
if not rows:
    st.markdown(f'<div class="notice info"><span class="t">{T("No alarms yet.")}</span> '
                f'{T("Start the story in Live Operations 3D or run scenario 2 (low stock at PP C) in the Simulation Center; the first alarm appears here.")}</div>',
                unsafe_allow_html=True)


def follow_up(a):
    """What happened after the alarm: the linked decision's status, who signed, when and why."""
    d = decs.get(a.get("decision_id"))
    if not d:
        return T("No dispatch decision linked") if not a.get("decision_id") else f"{a['decision_id']}: {T('decision not found')}"
    st_badge = docket.pill(T("Pending"), "appr") if d["status"] in STATUS else ui.badge(d["status"])
    parts = [f"{d['id']} {st_badge}"]
    if d.get("decided_by"):
        parts.append(f"{T('by')} {ui.e(d['decided_by'])}")
    if d.get("decided_at"):
        parts.append(ui.hhmmss(d["decided_at"]))
    if d.get("note"):
        parts.append(f"{T('Reason')}: {ui.e(d['note'])}")
    return " · ".join(parts)


for a in rows:
    d = decs.get(a.get("decision_id")) or {}
    status = T(STATUS.get(d.get("status"), d.get("status") or "No decision"))
    late = alarms.rec_late(a.get("recommendation"))
    ack = (T("acknowledged") + (f" {ui.hhmmss(a['acknowledged_at'])}" if a.get("acknowledged_at") else "")) if a["acknowledged"] else ""
    with st.expander(f"{a.get('clock') or ui.hhmmss(a['ts'])} · {a['title']}"
                     + (f"  ·  {T('Late')}" if late else "") + f"  ·  {status}" + (f"  ·  {ack}" if ack else ""), expanded=False, icon=":material/notifications_active:"):
        st.markdown(f'<div class="notice info"><span class="t">{T("Follow-up")}</span><br>{follow_up(a)}'
                    + (f'<br>{T("Acknowledged")} {ui.hhmmss(a["acknowledged_at"])}' if a.get("acknowledged_at") else "") + "</div>",
                    unsafe_allow_html=True)
        alarms.card(a)
        st.code(a["text"], language=None)
