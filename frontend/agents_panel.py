"""Per-enterprise 'AI Agent Monitoring' tab: agent registry status + run an agent directly on its own enterprise API."""
import streamlit as st

import ui
from client import get, post
from i18n import T


def render(enterprise, endpoints):
    """endpoints: {agent name: path on this enterprise API}."""
    agents = [a for a in (get("orchestrator", "/agents") or []) if a["host"] == enterprise]
    # one column per agent so the cards line up with the run buttons below
    st.markdown(f'<div class="slips" style="grid-template-columns:repeat({max(len(agents), 1)},minmax(0,1fr));margin-bottom:10px">'
                + "".join(ui.agent_card(a) for a in agents) + "</div>", unsafe_allow_html=True)
    st.caption(T("These agents run inside this enterprise. The Global Orchestrator calls them during a scenario; you can also run one here on its own."))
    cols = st.columns(len(endpoints))
    for c, (name, path) in zip(cols, endpoints.items()):
        if c.button(f"{T('Run')} {name}", key=f"run-{path}", use_container_width=True):
            try:
                st.session_state[f"out-{enterprise}"] = post(enterprise, path)
            except RuntimeError as e:
                st.error(str(e))
    out = st.session_state.get(f"out-{enterprise}")
    if out:
        with st.container(border=True):
            st.markdown(f"**{out['agent']}** {ui.badge(out['status'])}", unsafe_allow_html=True)
            for line in out["log"]:
                st.markdown(f"- {line}")
            st.caption(f"{T('Run time')}: {out['duration_ms']} ms")
            with st.expander(T("Inputs and outputs (JSON)")):
                st.json({"inputs": out["inputs"], "outputs": out["outputs"]}, expanded=False)
    msgs = [m for m in (get("orchestrator", "/messages?limit=200") or []) if enterprise in (m["from_enterprise"], m["to_enterprise"])]
    if msgs:
        ui.section("Agent execution log", "A2A messages involving this enterprise")
        with st.container(height=380, border=False):
            st.markdown("".join(ui.message_bubble(m) for m in msgs[:40]), unsafe_allow_html=True)
