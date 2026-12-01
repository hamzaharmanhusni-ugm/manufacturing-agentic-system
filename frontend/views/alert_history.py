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
st.markdown(f'<div class="subtle" style="margin-bottom:10px">{alarms.channel_pill(data)} &nbsp;{len(rows)} {T("alarm(s), last 50 kept")} &middot; '
            f'{T("audit trail, append-only")}<br>{T("Two kinds")}: {T("Low stock at a packing plant = ships found + distance + gap")} &middot; '
            f'{T("Disruption (storm, delay, supplier) = replan")}</div>', unsafe_allow_html=True)
if not rows:
    st.info(T("No alarms yet. Try Live Operations 3D (Reset story, Play) or Simulation Center, scenario 2 Low stock at PP C."))

STATUS = {"Requires human approval": "Pending"}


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
                     + (f"  ·  {T('LATE')}" if late else "") + f"  ·  {status}" + (f"  ·  {ack}" if ack else ""), expanded=False, icon=":material/notifications_active:"):
        st.markdown(f'<div class="notice info"><span class="t">{T("Follow-up")}</span><br>{follow_up(a)}'
                    + (f'<br>{T("Acknowledged")} {ui.hhmmss(a["acknowledged_at"])}' if a.get("acknowledged_at") else "") + "</div>",
                    unsafe_allow_html=True)
        alarms.card(a)
        st.code(a["text"], language=None)
