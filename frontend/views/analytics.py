"""KPI and performance evaluation."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import charts
import ui
from client import get
from i18n import T

ui.guard("global")
ui.header("KPI & Analytics", "All values are computed live from the enterprise APIs on synthetic data; before-AI values are illustrative assumptions")

data = get("orchestrator", "/kpis")
if not ui.check(data):
    st.stop()
k, base, hist = data["current"], data["baseline_manual"], data["history"]
decisions = get("orchestrator", "/decisions") or []
decided = [d for d in decisions if d.get("status") in ("Approved", "Rejected")]
rejected = sum(d["status"] == "Rejected" for d in decided)


def pct(x):
    return f"{x:.0%}" if x is not None else "n/a"


def mins(sec):
    return f"{sec / 60:.1f} min" if sec is not None else "n/a"


resp = k.get("dispatch_response_s")
ui.kpis([(T("Forecast error (WAPE)"), f"{k.get('wape', 0):.1%}", T("lower is better")),
         (T("Arrival time error"), f"{k.get('eta_mae_hours')} h", T("average miss per voyage")),
         (T("Products at stock-out risk"), k.get("stockout_events"), T("under 3 days of cover"), "bad" if k.get("stockout_events") else "good"),
         ("Avg days of cover", k.get("avg_days_of_cover"), T("all plants and cement types")), ("On-time delivery", pct(k.get("on_time_delivery")), T("synthetic voyages")),
         ("Dispatch response", mins(resp), (f"{resp:.0f} s, " + T("last run")) if resp else T("no run yet"))])
ui.kpis([("Agent success", pct(k.get("agent_success_rate")), "worker calls"), ("API success", pct(k.get("api_success_rate")), "cross-enterprise"),
         ("Sync rate", pct(k.get("sync_rate")), "enterprises synced"), (T("Plan changes"), k.get("replanning_events"), T("after a disruption")),
         ("Human approval rate", pct(k.get("human_approval_rate")) if decided else "-", T("approved / decided") if decided else T("No decisions yet")),
         ("Override rate", f"{rejected / len(decided):.0%}" if decided else "-", T("rejected / decided") if decided else T("No decisions yet"), "warn" if rejected else ""),
         ("Pending decisions", k.get("pending_decisions"), "awaiting approval", "warn")])

st.subheader("Before AI vs after AI")
st.caption(base["note"])
# same units and formats as the KPI cards above
rows = [(T("Dispatch response (minutes)"), base["dispatch_response_s"] / 60, (resp or 0) / 60, "{:.1f} min"),
        (T("Forecast error (WAPE)"), k.get("wape_naive_baseline"), k.get("wape"), "{:.1%}"),
        (T("Products at stock-out risk"), base["stockout_events"], k.get("stockout_events"), "{:.0f}"),
        ("Avg days of cover", base["avg_days_of_cover"], k.get("avg_days_of_cover"), "{:.1f} d"),
        ("On-time delivery", base["on_time_delivery"], k.get("on_time_delivery"), "{:.0%}")]
c = st.columns(len(rows))
for col, (name, b, a, f) in zip(c, rows):
    top = max(b or 0, a or 0) or 1
    fig = go.Figure([go.Bar(x=[T("Before AI"), T("After AI")], y=[b, a], marker_color=["#cbd5e1", "#0f766e"],
                            text=[f.format(b) if b is not None else "", f.format(a) if a is not None else ""], textposition="outside", cliponaxis=False)])
    fig.update_layout(title=dict(text=T(name), font=dict(size=12)), height=260, yaxis=dict(visible=False, range=[0, top * 1.2]))
    charts.show(fig, col)
st.caption(T("On-time delivery is lower after AI because the 78 % before value is an assumed baseline, while the after-AI value is measured "
             "on synthetic voyages that include weather and equipment delays."))

st.subheader("Normal operation vs disruption")
if not hist:
    st.info("Run scenarios in the Simulation Center to fill this comparison.")
else:
    metrics = {"avg_days_of_cover": "Avg days of cover", "stockout_events": "Products at stock-out risk", "on_time_delivery": "On-time delivery (%)",
               "vessels_delayed": "Vessels delayed", "min_material_coverage": "Lowest material coverage (%)"}
    as_pct = {"on_time_delivery", "min_material_coverage"}

    def val(d, m):
        v = d.get(m)
        return round(v * 100, 1) if v is not None and m in as_pct else v

    # ponytail: only the last 6 runs, the full list stays in the table below
    last = list(enumerate(hist))[-6:]
    h = pd.DataFrame([{"run": f"{T('Run')} {i + 1}", "title": x["title"], "metric": T(lbl),
                       "value": val(x["after"], m) or 0}
                      for i, x in last for m, lbl in metrics.items()])
    h = h[h.groupby("metric").value.transform(lambda v: v.abs().sum() > 0)]  # an all-zero metric is an empty panel
    n = h.metric.nunique()
    fig = px.bar(h, x="run", y="value", facet_col="metric", facet_col_wrap=n, height=330, hover_name="title",
                 color_discrete_sequence=["#0f766e"], facet_col_spacing=0.06)
    fig.update_yaxes(matches=None, showticklabels=True, title=None, rangemode="tozero")
    fig.update_xaxes(title=None, tickangle=0, tickfont=dict(size=10))
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1], font=dict(size=11)))
    fig.update_layout(showlegend=False, margin=dict(r=30))
    charts.show(fig)
    st.caption(T("Values after each run, last six runs") + ": " + "; ".join(f"{T('Run')} {i + 1}: {x['title']}" for i, x in last)
               + ". " + T("Metrics that stayed at zero are hidden. The table lists every run."))
    tbl = pd.DataFrame([{T("Run"): i + 1, T("Scenario run"): x["title"], T("Time"): x["ts"].replace("T", " ")[:16],
                         **{f"{T(lbl)} ({T('before')})": val(x["before"], m) for m, lbl in metrics.items()},
                         **{f"{T(lbl)} ({T('after')})": val(x["after"], m) for m, lbl in metrics.items()}} for i, x in reversed(list(enumerate(hist)))])
    st.dataframe(tbl.fillna("-"), hide_index=True, use_container_width=True)

st.subheader("Original dispatch plan vs adaptive dispatch plan")
runs = [r for r in (get("orchestrator", "/runs") or []) if r["scenario"] == "shipping_disruption"]
if not runs:
    st.info("Run scenario 4 (shipping disruption) to see the adaptive replanning comparison.")
else:
    run = get("orchestrator", f"/runs/{runs[0]['id']}")
    comp = pd.DataFrame(run.get("comparison") or [])
    if len(comp):
        fig = go.Figure([go.Bar(x=comp.plant_id, y=comp.original_arrival_h, name="Original plan arrival (h)", marker_color="#cbd5e1",
                                text=comp.original_vessel, textposition="inside"),
                         go.Bar(x=comp.plant_id, y=comp.adaptive_arrival_h, name="Adaptive plan arrival (h)", marker_color="#0f766e",
                                text=comp.adaptive_vessel, textposition="inside")])
        fig.add_scatter(x=comp.plant_id, y=comp.stockout_days * 24, mode="markers", name="Projected stock-out (h)", marker=dict(color="#dc2626", size=12, symbol="x"))
        fig.update_layout(barmode="group", height=360, yaxis_title=T("Hours until arrival"))
        charts.show(fig)
        st.dataframe(comp.fillna("-"), hide_index=True, use_container_width=True,
                     column_config={"plant_id": T("Packing plant"), "original_vessel": T("Original vessel"), "adaptive_vessel": T("Adaptive vessel"),
                                    "original_arrival_h": st.column_config.NumberColumn(T("Original arrival (h)"), format="%.1f"),
                                    "adaptive_arrival_h": st.column_config.NumberColumn(T("Adaptive arrival (h)"), format="%.1f"),
                                    "stockout_days": st.column_config.NumberColumn(T("Stock-out (days)"), format="%.1f"),
                                    "changed": T("Vessel changed")})
