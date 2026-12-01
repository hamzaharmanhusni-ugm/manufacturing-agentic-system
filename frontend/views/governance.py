"""Security and governance: RBAC, data-sharing policies, audit trail, API access logs, auth demo."""
import httpx
import pandas as pd
import streamlit as st

import charts
import ui
from client import get
from i18n import T
from shared.config import url


def mask(k):
    return f"{k[:4]}****" if k else "-"


PAGE = {"global": "Global pages", "manufacturer": "Cement Manufacturing", "shipping": "Shipping & Logistics", "distribution": "Distribution",
        "supplier": "Supplier & Procurement", "governance": "Governance & Security"}


def yes(b):
    return T("Yes") if b else T("No")


ui.guard("governance")
ui.header("Governance & Security", "Code decides, AI explains, people act", synthetic=False)

gov = get("orchestrator", "/governance")
if not ui.check(gov):
    st.stop()
tabs = st.tabs([T(x) for x in ["Roles (RBAC)", "Data-sharing policies", "Audit trail", "API access logs", "Authentication test", "Guardrails"]])

with tabs[0]:
    approvers = [r for r, v in gov["roles"].items() if v["approve"]]
    ui.alert(T("Only people approve a dispatch"), f"{T('Who can approve a dispatch')}: {', '.join(approvers)}.", severity="info")
    charts.rich([T("Role"), T("Pages"), T("Manufacturer tabs"), T("Approve dispatch"), T("Run scenarios"), T("API key")],
                [[r, ", ".join(T(PAGE.get(x, x)) for x in v["views"]), T("All") if v["tabs"] == "all" else ", ".join(T(x) for x in v["tabs"]),
                  yes(v["approve"]), yes(v["simulate"]), mask(v["key"])] for r, v in gov["roles"].items()])
    st.caption(T("API keys are masked (first 4 characters). A Packing Plant Manager role is planned: read access to one plant's silos and "
                 "incoming vessels, no approval rights. It is not active in this prototype."))
    ui.section("Approval rules")
    st.markdown("\n".join("- " + T(x) for x in [
        "Agents only recommend. Every dispatch waits in the state 'Requires human approval'.",
        "A rejection requires a written reason; the request is refused without one.",
        "After a rejection the planner drops that vessel for that plant and plans again (replan), so the next option is proposed.",
        "The audit log is append-only: approvals, rejections with reason, denied attempts, scenario runs and resets are added, never edited.",
    ]))

with tabs[1]:
    st.caption(T("Each enterprise API enforces its own policy G_i. Example: the orchestrator cannot read raw price and margin (manufacturer) or engine data (shipping)."))
    pols = list(gov["enterprise_policies"].items())
    for i in range(0, len(pols), 2):
        cols = st.columns(2)
        for c, (ent, pol) in zip(cols, pols[i:i + 2]):
            with c:
                ui.section(T(ent.title()), T("Who may read what"))
                charts.rich([T("Caller"), T("Allowed scopes")], [[p, ", ".join(sc)] for p, sc in pol.items()])

with tabs[2]:
    au = pd.DataFrame(get("orchestrator", "/audit") or [])
    ui.section("Audit trail", "Append-only, newest first")
    if len(au):
        with st.container(height=460, border=False):
            charts.rich([T("Time"), T("Actor"), T("Action"), T("Detail")],
                        [[t, a, T(x).capitalize(), d] for t, a, x, d in zip(charts.when(au.ts), au.actor, au.action, au.detail.fillna(""))])
    runs = pd.DataFrame(get("orchestrator", "/runs") or [])
    ui.section("Agent activity history", "Scenario runs and how long they took")
    if len(runs):
        st.dataframe(charts.table(runs.assign(s=charts.when(runs.started), f=charts.when(runs.finished)),
                                  {"id": "Run", "title": "Scenario", "status": "Status", "s": "Started", "f": "Finished", "duration_s": "Duration (s)"},
                                  {"duration_s": "{:.1f}"}), hide_index=True, use_container_width=True, height=charts.rows_height(min(len(runs), 12)))
    else:
        st.caption(T("No scenario runs yet."))

with tabs[3]:
    logs = get("orchestrator", "/api-logs") or {}
    st.caption(T("Every call between the orchestrator and the enterprise APIs is logged on both sides. Times are in milliseconds."))
    ob = pd.DataFrame(logs.get("outbound", []))
    ui.section("Outbound", "Orchestrator to enterprises")
    if len(ob):
        st.dataframe(charts.table(ob.assign(t=charts.when(ob.ts), ok_l=ob.ok.map(yes)),
                                  {"t": "Time", "target": "Enterprise", "method": "Method", "path": "Path", "status": "HTTP status", "ms": "Time (ms)",
                                   "ok_l": "Succeeded", "attempt": "Attempt"}, {"ms": "{:.0f}", "status": "{:.0f}", "attempt": "{:.0f}"}),
                     hide_index=True, use_container_width=True, height=charts.rows_height(10))
    ib = pd.DataFrame(logs.get("inbound", []))
    ui.section("Inbound", "Logged by each enterprise API")
    if len(ib):
        f = st.multiselect(T("Enterprise"), sorted(ib.enterprise.unique()), default=sorted(ib.enterprise.unique()))
        ib = ib[ib.enterprise.isin(f)]
        st.dataframe(charts.table(ib.assign(t=charts.when(ib.ts)),
                                  {"t": "Time", "enterprise": "Enterprise", "method": "Method", "path": "Path", "principal": "Caller", "role": "Role",
                                   "status": "HTTP status", "ms": "Time (ms)"}, {"ms": "{:.0f}", "status": "{:.0f}"}),
                     hide_index=True, use_container_width=True, height=charts.rows_height(10))

with tabs[4]:
    st.markdown(T("Send a live request to an enterprise API with a chosen key to see authentication (401) and policy (403) checks."))
    a, b, c = st.columns(3)
    ent = a.selectbox(T("Enterprise API"), ["manufacturer", "shipping", "distribution", "supplier"], format_func=lambda x: T(x.title()))
    path = b.text_input(T("Path"), {"manufacturer": "/marketing/prices", "shipping": "/vessels/internal", "distribution": "/distributors",
                                    "supplier": "/purchase-orders"}[ent])
    key = c.selectbox("X-API-Key", format_func=lambda k: f"{k.removeprefix('key-')} ({mask(k)})", options=["key-global-orchestrator", "key-global-admin",
                      "key-manufacturer-portal", "key-shipping-portal", "key-distribution-portal", "key-supplier-portal", "invalid-key"])
    if st.button(T("Send request"), type="primary"):
        r = httpx.get(url(ent) + path, headers={"X-API-Key": key}, timeout=30)
        (st.success if r.is_success else st.error)(f"HTTP {r.status_code}")
        st.code(r.text[:800])

with tabs[5]:
    charts.rich([T("Guardrail"), T("How it is enforced")], [[T(g), T(i)] for g, i in [
        ("Deterministic numbers", "Scores, ETA and rankings are computed by code (decision engine and ML models), never by the language model"),
        ("Bounded AI output", "The Narrator uses a template; optional LLM text is rejected if it introduces any number that is not in the facts"),
        ("Fail-safe delivery", "If the LLM fails, the computed plan is delivered without narration"),
        ("Alert once", "Low-stock events fire once per series and re-arm after recovery"),
        ("Cross-company data sharing", "Per-enterprise scopes (G_i); price and margin leave the manufacturer only as grades"),
        ("Human in the loop", "Every dispatch is 'Requires human approval'; only authorised roles may approve"),
        ("Audit trail", "Append-only log of scenario runs, approvals, rejections (with reason), denied attempts and resets"),
        ("Feedback loop", "A rejection needs a reason and triggers a replan without the rejected vessel"),
        ("Secret handling", "API keys are shown masked in the dashboard"),
    ]])
