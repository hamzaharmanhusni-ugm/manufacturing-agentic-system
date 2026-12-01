"""Architecture: layer view, two information channels, decision method (SAW + AHP), E_i = (U, M, D, A, P, G) per enterprise."""
import pandas as pd
import streamlit as st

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
    (T("Channel 1: event alarm (push)"), [T("Pop-up in the dashboard"), T("Alert history"), T("Telegram when TELEGRAM_TOKEN is set")]),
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
                  "when TELEGRAM_TOKEN is set."))
with c2.container(border=True):
    st.markdown(f"**{T('2. Ask the agents (prompt)')}**")
    st.markdown(T("A user asks a question in plain language. Claude Haiku (claude-haiku-5-5) calls the agents as tools and answers only "
                  "with the numbers they return. A number guard rejects any figure that did not come from an agent."))

# ------------------------------------------------------------------ decision method
ui.section("Decision method", T("SAW ship ranking with AHP-derived weights; code decides, people approve"))
st.image(str(ART / "decision-flow.png"), use_container_width=True)
crit = ["arrival_hours", "capacity_ton", "proven_calls", "evidence", "wave_m"]
names = [T("Arrival time"), T("Capacity"), T("Proven calls"), T("Data quality (GPS evidence)"), T("Wave height")]
st.dataframe(pd.DataFrame([{T("Criterion"): n, T("Type"): T("cost") if k in SHIP_COST else T("benefit"), T("Weight used"): SHIP_WEIGHTS[k]}
                           for k, n in zip(crit, names)]), hide_index=True, use_container_width=True)
st.markdown(T("**Hard filters (veto) before ranking:** vessel in maintenance; committed or loaded with cargo for another plant; "
              "cement type not carried; wave above 2.5 m; Weibull 14-day failure risk above 50 %. "
              "**Slack rule:** arrival less than 24 h before stock-out is flagged. **Assignment:** greedy, highest-priority plant first, "
              "one vessel per plant."))
st.markdown(T("**Sensitivity:** the arrival and capacity weights are moved by +/-20 % and the planner reports whether the winning vessel changes."))

with st.container(border=True):
    st.markdown(f"**{T('Where the weights come from')}**")
    r = ahp(SHIP_AHP)
    st.caption(T("AHP pairwise comparison (Saaty scale). Row criterion compared with column criterion."))
    st.dataframe(pd.DataFrame([[round(x, 2) for x in row] for row in SHIP_AHP], index=names, columns=names), use_container_width=True)
    st.dataframe(pd.DataFrame({T("Criterion"): names, T("AHP weight"): r["weights"], T("Weight used"): [SHIP_WEIGHTS[k] for k in crit]}),
                 hide_index=True, use_container_width=True)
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
        st.dataframe(pd.DataFrame([{"principal": k, "scopes": ", ".join(v)} for k, v in (e["G"] or {}).items()]), hide_index=True, use_container_width=True)
if by_host.get("orchestrator"):
    st.caption(T("Hosted by the Global Orchestrator") + ": " + ", ".join(by_host["orchestrator"]))

ui.section("Heterogeneous technology choices", "prototype, not the organisations' real systems")
st.dataframe(pd.DataFrame([
    {"Enterprise": "Cement Manufacturer", "Database": "PostgreSQL (Docker)", "Data shape": "relational, snake_case, tons", "API": "REST JSON :8001", "Origin": "proposal"},
    {"Enterprise": "Shipping & Logistics", "Database": "MongoDB (Docker)", "Data shape": "nested documents, camelCase", "API": "REST JSON :8002", "Origin": "proposal (subsidiary)"},
    {"Enterprise": "Distribution", "Database": "SQLite file", "Data shape": "raw SQL, 50 kg bags", "API": "REST JSON :8003", "Origin": "prototype extension"},
    {"Enterprise": "Supplier & Procurement", "Database": "PostgreSQL (Docker)", "Data shape": "ERP CSV export, UPPER_SNAKE", "API": "REST JSON :8004", "Origin": "prototype extension"},
]), hide_index=True, use_container_width=True)

ui.section("What comes from the proposal and what was added")
st.dataframe(pd.DataFrame([
    {"Component": "7 core agents (Orchestrator, ML Forecasting, Demand & Priority, Stock Monitoring, Fleet Tracking, Dispatch Planner, Narrator)", "Source": "proposal"},
    {"Component": "Voyage Weather Agent (Open-Meteo Marine forecast, 6-hourly departure windows over 72 h, weather delay tolerance)", "Source": "prototype extension"},
    {"Component": "LightGBM champion, TFT challenger, RF ETA, ARIMA stock-out, Weibull maintenance, geofence status", "Source": "proposal (TFT in simulation mode)"},
    {"Component": "Eq. 14 priority grades, SAW ship ranking, greedy assignment, weights 0.35/0.20/0.20/0.15/0.10", "Source": "proposal"},
    {"Component": "AHP consistency check of the SAW weights, +/-20 % sensitivity, reject-with-reason replan", "Source": "course requirement (SPKC)"},
    {"Component": "Distribution and Supplier enterprises, Distribution Agent, Procurement Agent", "Source": "academic prototype extension"},
    {"Component": "DBSCAN vessel activity detection", "Source": "course requirement (added next to the proposal's geofence rule)"},
    {"Component": "All datasets (9 plants, 22 silos, 19 vessels, 282 voyages, sales, weather, distributors, suppliers)", "Source": "synthetic"},
]), hide_index=True, use_container_width=True)
st.markdown("API documentation (Swagger): [Orchestrator :8000](http://localhost:8000/docs) · [Manufacturer :8001](http://localhost:8001/docs) · "
            "[Shipping :8002](http://localhost:8002/docs) · [Distribution :8003](http://localhost:8003/docs) · [Supplier :8004](http://localhost:8004/docs)")
