"""Architecture: layer view, two information channels, decision method (SAW + AHP), E_i = (U, M, D, A, P, G) per enterprise."""
import streamlit as st

import charts
import ui
from client import get
from i18n import T
from shared.decision_engine import SHIP_AHP, SHIP_COST, SHIP_WEIGHTS, ahp

ART = __import__("pathlib").Path(__file__).resolve().parents[1] / "static" / "arch"  # illustrations drawn with ChatGPT, checked against the code

ui.header("Architecture", "Every enterprise is an independent environment E_i = (U_i, M_i, D_i, A_i, P_i, G_i)", synthetic=False)

arch = get("orchestrator", "/architecture")
agents = get("orchestrator", "/agents") or []
if not ui.check(arch):
    st.stop()
by_host = {}
for a in agents:
    by_host.setdefault(a["host"], []).append(a["name"])
n_agents = len(agents) or 10

# ------------------------------------------------------------------ layer view
ui.section("Layer view", T("{n} agents across one orchestrator and four enterprise APIs").format(n=n_agents))
st.image(str(ART / "architecture.png"), use_container_width=True,
         caption=T("People use one dashboard. The orchestrator asks the agents inside each enterprise over A2A; every agent reads only its own data."))


def layer(title, cells):
    """One horizontal layer: a label, then one bordered box per cell (heading, bullet lines)."""
    st.markdown(f"<div class='subtle'><b>{T(title)}</b></div>", unsafe_allow_html=True)
    for col, (head, body) in zip(st.columns(len(cells)), cells):
        with col.container(border=True):
            st.markdown(f"**{head}**\n\n" + "\n".join(f"- {x}" for x in body))


def ag(host):
    return by_host.get(host, [])


details = st.expander(T("The same layers as text"))
with details:
  layer("1. People and channels", [
    (T("Head office and enterprise managers"), [T("Streamlit dashboards :3000"), T("Pages and actions filtered by role"), T("Approve, or reject with a reason")]),
    (T("Channel 1: event alarm (push)"), [T("Pop-up in the dashboard"), T("Alert history"), T("Telegram message, when configured")]),
    (T("Channel 2: Ask the agents (prompt)"), [T("Question in plain language"), T("Claude Haiku calls the agents as tools")]),
])
  layer("2. Global Orchestrator :8000", [(a["name"], [T(a["role"])]) for a in agents if a["host"] == "orchestrator"] or [("Orchestrator", ["-"])])
  layer("3. Enterprise APIs, agents and data stores", [
    ("E1 Manufacturer :8001", ag("manufacturer") + ["PostgreSQL"]),
    ("E2 Shipping :8002", ag("shipping") + ["MongoDB", "Open-Meteo Marine API"]),
    ("E3 Distribution :8003", ag("distribution") + ["SQLite", T("prototype extension")]),
    ("E4 Supplier :8004", ag("supplier") + ["PostgreSQL", T("prototype extension")]),
])
  st.caption(T("The orchestrator calls each agent over HTTP with an X-API-Key (A2A task call). Each agent reads only its own enterprise "
             "database. Results return to the Dispatch Planner, the Narrator explains them, and a person approves or rejects; "
             "a rejection starts a replan."))

# ------------------------------------------------------------------ two channels
ui.section("Two information channels")
st.image(str(ART / "two-channels.png"), use_container_width=True)
c1, c2 = st.columns(2)
with c1.container(border=True):
    st.markdown(f"**{T('1. Event-driven alarm (push)')}**")
    st.markdown(T("A sensor crosses a rule (silo below threshold, vessel delay, high wave). The orchestrator runs the agents on its own "
                  "and pushes the result to head office: a pop-up in the dashboard, an entry in Alert history, and a Telegram message "
                  "when Telegram is configured."))
with c2.container(border=True):
    st.markdown(f"**{T('2. Ask the agents (prompt)')}**")
    st.markdown(T("A user asks a question in plain language. Claude Haiku (claude-haiku-5-5) calls the agents as tools and answers only "
                  "with the numbers they return. A number guard rejects any figure that did not come from an agent."))

# ------------------------------------------------------------------ decision method
ui.section("Decision method", T("SAW ship ranking with AHP-derived weights; code decides, people approve"))
st.image(str(ART / "decision-flow.png"), use_container_width=True)
crit = ["arrival_hours", "capacity_ton", "proven_calls", "evidence", "wave_m"]
names = [T("Arrival time"), T("Capacity"), T("Proven calls"), T("Data quality (GPS evidence)"), T("Wave height")]
r = ahp(SHIP_AHP)
c1, c2 = st.columns([3, 2], gap="large")
charts.rich([T("Criterion"), T("Type"), T("AHP weight"), T("Weight used")],
            [[n, T("cost (lower is better)") if k in SHIP_COST else T("benefit (higher is better)"), f"{w:.3f}", f"{SHIP_WEIGHTS[k]:.2f}"]
             for k, n, w in zip(crit, names, r["weights"])], num=(2, 3), where=c1)
c2.markdown(T("**Hard filters (veto) before ranking:** vessel in maintenance; committed or loaded with cargo for another plant; "
              "cement type not carried; wave above 2.5 m; Weibull 14-day failure risk above 50 %. "
              "**Slack rule:** arrival less than 24 h before stock-out is flagged. **Assignment:** greedy, highest-priority plant first, "
              "one vessel per plant."))
c2.markdown(T("**Sensitivity:** the arrival and capacity weights are moved by +/-20 % and the planner reports whether the winning vessel changes."))

ui.section("Where the weights come from", "AHP pairwise comparison (Saaty scale). Row criterion compared with column criterion.")
short = [T("Arrival"), T("Capacity"), T("Calls"), T("Evidence"), T("Wave")]
c1, c2 = st.columns([3, 2], gap="large")
charts.rich([""] + short, [[n] + [f"{x:.2f}" for x in row] for n, row in zip(names, SHIP_AHP)], num=(1, 2, 3, 4, 5), where=c1)
with c2:
    ui.kpis([("lambda max", r["lambda_max"], "n = 5", ""), ("CI", r["CI"], "(lambda max - n) / (n - 1)", ""),
             ("CR", r["CR"], T("consistent") if r["CR"] < 0.10 else T("inconsistent"), "appr" if r["CR"] < 0.10 else "bad")])
    st.caption(T("CR below 0.10 means the judgements are consistent. The planner keeps the proposal weights; AHP confirms their order "
                 "and consistency. The largest gap is evidence: 0.185 by AHP, 0.15 used."))

# ------------------------------------------------------------------ enterprises
ui.section("Enterprise environments E_i")
labels = {"U": T("U · Users and roles"), "M": T("M · Application modules"), "D": T("D · Local datasets"), "A": T("A · AI agents"),
          "P": T("P · Protocols and APIs"), "G": T("G · Governance policy")}
cols = st.columns(4)
for c, (ent, e) in zip(cols, arch.items()):
    e = {**e, "A": by_host.get(ent, e["A"])}  # live agent registry, so new agents appear without editing ARCH
    with c.container(border=True):
        st.markdown(f"**{ent.title()}** <span class='tag'>{e['origin']}</span>", unsafe_allow_html=True)
        for key in "UMDAP":
            st.markdown(f"<div class='subtle'><b>{labels[key]}</b></div>", unsafe_allow_html=True)
            st.markdown("\n".join(f"- {x}" for x in e[key]))
        st.markdown(f"<div class='subtle'><b>{labels['G']}</b></div>", unsafe_allow_html=True)
        st.markdown("\n".join(f"- **{k}**: {', '.join(v)}" for k, v in (e["G"] or {}).items()))
if by_host.get("orchestrator"):
    st.caption(T("Hosted by the Global Orchestrator") + ": " + ", ".join(by_host["orchestrator"]))

ui.section("Heterogeneous technology choices", "prototype, not the organisations' real systems")
charts.rich([T("Enterprise"), T("Database"), T("Data shape"), T("API"), T("Origin")], [
    [T("Cement Manufacturing"), "PostgreSQL (Docker)", T("relational, snake_case, tons"), "REST JSON :8001", T("proposal")],
    [T("Shipping & Logistics"), "MongoDB (Docker)", T("nested documents, camelCase"), "REST JSON :8002", T("proposal (subsidiary)")],
    [T("Distribution"), T("SQLite file"), T("raw SQL, 50 kg bags"), "REST JSON :8003", T("prototype extension")],
    [T("Supplier & Procurement"), "PostgreSQL (Docker)", T("ERP CSV export, UPPER_SNAKE"), "REST JSON :8004", T("prototype extension")],
])

ui.section("What comes from the proposal and what was added")
charts.rich([T("Component"), T("Source")], [[T(c), T(src)] for c, src in [
    ("7 core agents (Orchestrator, ML Forecasting, Demand & Priority, Stock Monitoring, Fleet Tracking, Dispatch Planner, Narrator)", "proposal"),
    ("Voyage Weather Agent (Open-Meteo Marine forecast, 6-hourly departure windows over 72 h, weather delay tolerance)", "prototype extension"),
    ("LightGBM champion, TFT challenger, RF ETA, ARIMA stock-out, Weibull maintenance, geofence status", "proposal (TFT in simulation mode)"),
    ("Eq. 14 priority grades, SAW ship ranking, greedy assignment, weights 0.35/0.20/0.20/0.15/0.10", "proposal"),
    ("AHP consistency check of the SAW weights, +/-20 % sensitivity, reject-with-reason replan", "course requirement (SPKC)"),
    ("Distribution and Supplier enterprises, Distribution Agent, Procurement Agent", "academic prototype extension"),
    ("DBSCAN vessel activity detection", "course requirement (added next to the proposal's geofence rule)"),
    ("All datasets (9 plants, 22 silos, 19 vessels, 282 voyages, sales, weather, distributors, suppliers)", "synthetic"),
]])
st.caption(T("API documentation (Swagger)") + ": [Orchestrator :8000](http://localhost:8000/docs) · [Manufacturer :8001](http://localhost:8001/docs) · "
           "[Shipping :8002](http://localhost:8002/docs) · [Distribution :8003](http://localhost:8003/docs) · [Supplier :8004](http://localhost:8004/docs)")
