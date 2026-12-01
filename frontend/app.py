"""Streamlit entry point: navigation, role sign-in simulation, notification tray."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT.parent)]

import streamlit as st  # noqa: E402

import alarms  # noqa: E402
import charts  # noqa: E402
import ui  # noqa: E402
from i18n import T  # noqa: E402
from client import get  # noqa: E402
from shared.rbac import ROLES  # noqa: E402

st.set_page_config(page_title="Cement Dispatch Control", page_icon=":material/local_shipping:", layout="wide")
st.markdown(ui.CSS, unsafe_allow_html=True)
charts.register()

with st.sidebar:
    st.markdown('<div class="brand"><div class="w">CEMENT DISPATCH CONTROL</div>'
                '<div class="d">Multi-enterprise agentic decision support</div></div>', unsafe_allow_html=True)

pages = {
    T("Global"): [st.Page("views/control_center.py", title=T("Control Center"), icon=":material/assignment:", default=True),
               st.Page("views/agent_office.py", title=T("Live Operations 3D"), icon=":material/smart_toy:"),
               st.Page("views/ask_agents.py", title=T("Ask the agents"), icon=":material/forum:"),
               st.Page("views/alert_history.py", title=T("Alert history"), icon=":material/notifications_active:"),
               st.Page("views/simulation.py", title=T("Simulation Center"), icon=":material/play_circle:"),
               st.Page("views/analytics.py", title=T("KPI & Analytics"), icon=":material/monitoring:")],
    T("Enterprises"): [st.Page("views/manufacturer.py", title=T("Cement Manufacturing"), icon=":material/factory:"),
                    st.Page("views/shipping.py", title=T("Shipping & Logistics"), icon=":material/directions_boat:"),
                    st.Page("views/distribution.py", title=T("Distribution"), icon=":material/local_shipping:"),
                    st.Page("views/supplier.py", title=T("Supplier & Procurement"), icon=":material/inventory_2:")],
    T("System"): [st.Page("views/architecture.py", title=T("Architecture"), icon=":material/account_tree:"),
               st.Page("views/governance.py", title=T("Governance & Security"), icon=":material/shield:")],
}
nav = st.navigation(pages)

with st.sidebar:
    st.segmented_control(T("Language"), ["English", "Bahasa Indonesia"], key="lang", default="English")
    st.selectbox(T("Signed in as"), list(ROLES), key="role", help="Role simulation: each role sees only what its enterprise policy shares")
    r = ROLES[st.session_state.role]
    st.caption(f"{T('Can sign dispatches')}: {T('yes') if r['approve'] else T('no')} · {T('Can run scenarios')}: {T('yes') if r['simulate'] else T('no')}")
    notes = get("orchestrator", "/notifications") or []
    mine = [n for n in notes if st.session_state.role == "Global Administrator" or n["role"] == st.session_state.role]
    with st.popover(f"{T('Notifications')} ({len(mine)})", icon=":material/notifications:", use_container_width=True):
        if not mine:
            st.caption(T("No notifications for this role."))
        for n in mine[:15]:
            st.markdown(f'<div class="notice {"critical" if n["severity"] == "critical" else ("info" if n["severity"] == "info" else "")}">'
                        f'<span class="t">{ui.e(n["channel"])} to {ui.e(n["role"])}</span><br>{ui.e(n["text"])}'
                        f'<div class="subtle">{ui.hhmmss(n["ts"])}</div></div>', unsafe_allow_html=True)
    alarms.watch()
    st.caption(T("Code decides · AI explains · People act"))

nav.run()
