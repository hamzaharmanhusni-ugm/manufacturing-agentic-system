---
version: 1
slug: "frontend-app-py"
primary_target: "frontend/app.py"
related_targets: ["frontend/ui.py","frontend/views/control_center.py","frontend/views/simulation.py"]
---

# Surface: Streamlit app (all pages), redesign to a modern operations console

Mode: Operate. Audience: lecturers watching a projector demo and head-office planners approving dispatches. Bilingual UI (English, Bahasa Indonesia). Owner chose "Konsol operasi modern" on 1 Dec 2026 and asked that every page be demo-ready (Control Center, Live Operations, Ask the agents, Simulation, KPI first).

## Direction contract

THESIS: The sea route is the interface. A head office watches its silos and ships on one bright harbour console, and agents surface answers as status cards and alarms. Refuses the printed-manifest density and the generic KPI-card wall.

OWN-WORLD: Cool concrete ground #eef2f6, white panels with 12px radius and a soft two-layer shadow, deep harbour sidebar #0c2233, ink #0f1b2d. One action colour, harbour teal #0f766e. Status vocabulary shared everywhere as dot pills: safe green #15803d, watch amber #b45309, critical red #dc2626, running sea blue #0369a1, approval violet #6d28d9. Archivo, tabular figures, sentence-case labels.

STORY: The viewer opens the console, sees which plant is critical and which ship is coming, gets an alarm card with the agents' answer, asks a follow-up in chat, and signs the dispatch.

FIRST VIEWPORT: Control Center = page head, one KPI band, the two information channels side by side, then the live dispatch run as a header card with agent cards in a grid and the approval panel beside the plan.

FORM: Operations console (maritime traffic and plant control rooms), code-led. Signature moment: the approval stamp lands on a signed dispatch; running agent cards pulse once in sea blue.

FINISH: finish review by reviewer agents and persona agents, then DESIGN.md rewritten from the built world.
