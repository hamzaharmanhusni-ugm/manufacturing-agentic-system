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

st.set_page_config(page_title="Cement Dispatch Control", page_icon=":material/local_shipping:", layout="wide", initial_sidebar_state="expanded")
st.markdown(ui.CSS, unsafe_allow_html=True)
charts.register()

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

# Top bar: notifications and profile sit at the top right, where people look for them.
notes = get("orchestrator", "/notifications") or []
st.session_state.setdefault("role", "Global Administrator")
st.session_state.setdefault("lang", "English")
mine = [n for n in notes if st.session_state.role == "Global Administrator" or n["role"] == st.session_state.role]
with st.container(key="topbar", horizontal=True, horizontal_alignment="right", gap="small"):
    with st.container(key="bell", width="content"):
        with st.popover(str(len(mine)) if mine else " ", icon=":material/notifications:"):
            tone = {"critical": "fail", "warning": "wait", "info": "live"}
            rows = "".join(
                f'<div class="nt-row"><span class="mk m-{tone.get(n["severity"], "appr")}"></span><div class="nt-body">'
                f'<div class="nt-text">{ui.e(n["text"])}</div>'
                f'<div class="nt-meta">{ui.e(n["channel"])} · {ui.e(n["role"])} · {ui.hhmmss(n["ts"])}</div></div></div>'
                for n in mine[:12])
            st.markdown(f'<div class="ntf"><div class="nt-head"><span>{T("Notifications")}</span>'
                        f'<span class="nt-count">{len(mine)} {T("for this role")}</span></div>'
                        + (rows or f'<div class="nt-empty">{T("No notifications for this role.")}</div>') + '</div>', unsafe_allow_html=True)
            st.page_link("views/alert_history.py", label=T("Open Alert history"), icon=":material/arrow_forward:")
    with st.container(key="profile", width="content"):
        with st.popover(st.session_state.role, icon=":material/account_circle:"):
            st.selectbox(T("Signed in as"), list(ROLES), key="role", help="Role simulation: each role sees only what its enterprise policy shares")
            st.segmented_control(T("Language"), ["English", "Bahasa Indonesia"], key="lang")
with st.sidebar:
    alarms.watch()

nav.run()
