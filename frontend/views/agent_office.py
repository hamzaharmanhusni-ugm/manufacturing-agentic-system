"""Live Operations: the agents as robot colleagues (left) and the physical world they act on (right), on one simulated clock.
A teaching view of the real case: demand drains silos, a sensor wakes the agents, a person signs, a vessel sails, the silo refills."""
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

import ui
from i18n import T
from client import role
from shared.config import url
from shared.rbac import can

ui.guard("global")
ui.header("Live Operations", "One simulated clock for the whole ecosystem: watch the agents think on the left and the real supply chain move on the right.")

st.markdown(f'<div class="notice info"><span class="t">{T("How to run the case.")}</span> '
            f'{T("Press Play. Plants sell cement every simulated hour and silos drain. When a silo falls below 25 %, the sensor wakes the agents, the clock stops and the plan waits for your signature in the approval box. After approval the vessel sails and the silo refills. A storm and a supplier problem arrive later in the story.")}</div>',
            unsafe_allow_html=True)

html = (Path(__file__).resolve().parent.parent / "office3d.html").read_text(encoding="utf-8")
html = (html.replace("__ORCH__", url("orchestrator").replace("127.0.0.1", "localhost"))
            .replace("__ROLE__", role())
            .replace("__LANG__", "id" if st.session_state.get("lang") == "Bahasa Indonesia" else "en")
            .replace("__CAN_APPROVE__", "true" if can(role(), "approve") else "false")
            .replace("__CAN_SIM__", "true" if can(role(), "simulate") else "false"))
components.html(html, height=940)  # room for the approval box above the map

c1, c2 = st.columns(2)
c1.page_link("views/control_center.py", label=T("Open the full dispatch docket"), icon=":material/assignment:")
c2.page_link("views/simulation.py", label=T("Analyse one scenario step by step"), icon=":material/play_circle:")

ui.section("How to read this view", "concepts from the course, shown by the agents and the world")
ROWS = [
    ("The clock runs and silo gauges on the map go down", "Plants sell cement every hour at their own daily demand.", "The environment an agent perceives"),
    ("The orange beacon flashes, a log line says \"IIoT silo sensor\"", "A rule fired (silo below 25 percent) and became an event.", "Event-driven architecture, reactive trigger"),
    ("The Orchestrator sends envelopes to the worker robots at once", "Task plan and parallel dispatch; agents never call each other.", "Orchestrator-worker, fan-out and fan-in"),
    ("A robot walks with a cyan ring; its screen shows silo levels, a forecast or a ranking", "The agent is working with its own tools inside its own enterprise API.", "Perceive, reason, act; tool use"),
    ("Envelopes cross between platforms", "Real messages crossing company boundaries with an API key.", "Agent-to-agent (A2A) communication, governance"),
    ("The Dispatch Planner's screen shows the chosen ship for each plant", "The plan comes from deterministic code (SAW, greedy assignment).", "Code decides"),
    ("The clock stops and the Approval box appears above the views", "Nothing moves in the real world until a person signs.", "Human in the loop: people act"),
    ("After approval the vessel sails on the map and the silo refills", "The decision changes the environment; the next sensor reading reflects it.", "Closed loop: act, then perceive again"),
    ("A storm turns a route red and slows a laden vessel; agents replan", "New information arrives mid-plan and the ecosystem adapts.", "Adaptive replanning"),
]
st.markdown('<table class="rt wrap"><tr>' + "".join(f"<th>{T(h)}</th>" for h in ("What you see", "What it means", "Agentic concept")) + "</tr>"
            + "".join("<tr>" + "".join(f"<td>{ui.e(T(c))}</td>" for c in r) + "</tr>" for r in ROWS) + "</table>"
            + "<style>table.rt.wrap td {white-space:normal;}</style>", unsafe_allow_html=True)
st.caption(T("All plant, vessel and demand data is synthetic.") + " Robot model: RobotExpressive by Tomás Laulhé (Quaternius), CC0 1.0. "
           "Rendering: three.js (MIT). Map: Leaflet (BSD 2-Clause), OpenStreetMap tiles and data.")
