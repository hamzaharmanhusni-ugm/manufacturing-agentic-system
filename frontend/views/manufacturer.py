"""Enterprise 1: Cement Manufacturing dashboard (Marketing + Operations)."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import agents_panel
import charts
import ui
from client import get
from i18n import T

ui.guard("manufacturer")
ui.header("Cement Manufacturing", "Silo stock, demand forecast and delivery priority for the nine packing plants")

plants = get("manufacturer", "/plants")
if not ui.check(plants):
    st.stop()
series = pd.DataFrame([s for p in plants for s in p["series"]])
pri = pd.DataFrame([{**p["priority"], "region": p["region"], "need_type": p["need"]["cement_type"], "needs_delivery": p["need"]["needs_delivery"]} for p in plants])
incoming = pd.DataFrame(get("manufacturer", "/incoming") or [])
lp = get("manufacturer", "/load-port") or {}
CEMENT = {"PCC": "#0f766e", "OPC": "#1e3a5f"}
series["key"] = series.plant_id + " " + series.cement_type

names = ["Executive", "Marketing", "Operations", "Forecasting", "Silo Monitoring", "Packing Plants", "Stock-out", "Agents", "Decision History"]
shown = [n for n in names if ui.tab_allowed(n)]
tabs = dict(zip(shown, st.tabs([T(n) for n in shown])))

if "Executive" in tabs:
    with tabs["Executive"]:
        top = pri.sort_values("rank").iloc[0]
        low = series.sort_values("stockout_days").iloc[0]
        ui.alert(f"{T('Supply first')}: {top.plant_id} ({T(top.region)})",
                 f"{T('priority score')} {top.priority_score:.2f} {T('of')} 5. {T('Earliest stock-out')}: {low.key} {T('in')} {low.stockout_days:.1f} {T('days')}.",
                 severity="critical" if low.stockout_days < 3 else "info")
        charts.kpis([("Packing plants", 9, "PP A to PP I"), ("Silos monitored", int(series.silos.sum()), "level sensors"),
                     ("Usable stock", f"{series.usable_ton.sum():,.0f} t", "above dead stock"),
                     ("Expected daily demand", f"{series.daily_demand_p50.sum():,.0f} t", "median forecast, next 14 days"),
                     ("Low-stock silos", int(series.low_stock.sum()), "level under 25 %", "bad" if series.low_stock.any() else "good"),
                     ("Incoming", f"{incoming.quantity_ton.sum() if len(incoming) else 0:,.0f} t", f"{len(incoming)} {T('deliveries')}"),
                     ("Load port stock", f"{sum(s['available_ton'] for s in lp.get('stock', [])):,.0f} t", f"{T('production')} x{lp.get('production_capacity_factor')}")])
        c1, c2 = st.columns(2)
        fig = px.bar(pri.sort_values("priority_score"), x="priority_score", y="plant_id", orientation="h", color_discrete_sequence=["#0f766e"],
                     height=330, title=T("Which plant to supply first (priority score 1 to 5)"), text="priority_score")
        fig.update_traces(texttemplate="%{text:.2f}", textposition="outside", cliponaxis=False)
        fig.update_layout(yaxis_title=None, xaxis=dict(title=T("Priority score (5 = supply first)"), range=[0, 5.4]))
        charts.show(fig, c1)
        # ponytail: plants sit close together, so names live in the tooltip; only points in the red zone get a small label.
        sc = series.assign(label=series.plant_id.where(series.stockout_days < 3, ""))
        fig = px.scatter(sc, x="days_of_cover", y="stockout_days", color="cement_type", text="label", height=330,
                         hover_name="key", hover_data={"label": False, "cement_type": False, "days_of_cover": ":.1f", "stockout_days": ":.1f", "daily_demand_p50": ":,.0f"},
                         labels={"days_of_cover": T("Days of cover"), "stockout_days": T("Days until stock-out"), "daily_demand_p50": T("Expected daily demand (t)")},
                         title=T("Days of cover vs days until stock-out"), color_discrete_map=CEMENT)
        fig.add_hrect(y0=0, y1=3, fillcolor="#fee2e2", opacity=0.5, line_width=0, layer="below")
        fig.update_traces(textposition="middle right", textfont_size=10, marker=dict(size=11))
        charts.show(fig, c2)
        st.caption(T("Red band: stock runs out within 3 days. Hover a point for the plant name."))

if "Marketing" in tabs:
    with tabs["Marketing"]:
        sales = get("manufacturer", "/marketing/sales")
        if ui.check(sales):
            s = pd.DataFrame(sales)
            s["date"] = pd.to_datetime(s["date"])
            pick = st.multiselect(T("Plants"), sorted(s.plant_id.unique()), default=["PP C", "PP F"])
            w = s[s.plant_id.isin(pick)].groupby([pd.Grouper(key="date", freq="W"), "plant_id"]).sales_ton.sum().reset_index()
            w = w[w.date <= s.date.max()]  # the running week is incomplete and would show as a false drop
            fig = px.line(w, x="date", y="sales_ton", color="plant_id", height=300, title=T("Historical sales (weekly, tons)"))
            fig.update_layout(xaxis_title=None, yaxis_title=T("Tons per week"))
            charts.show(fig)
            sop = get("manufacturer", "/marketing/sop")
            if ui.check(sop):
                sop = pd.DataFrame(sop)
                cur = sop[sop.month == sop.month.min()]
                last30 = s[s.date > s.date.max() - pd.Timedelta(days=30)].groupby(["plant_id", "cement_type"]).sales_ton.sum().reset_index()
                cmp_ = cur.merge(last30, on=["plant_id", "cement_type"])
                xs = cmp_.plant_id + "<br>" + cmp_.cement_type
                fig = go.Figure([go.Bar(x=xs, y=cmp_.planned_sales_ton, name=T("S&OP plan (month)"), marker_color="#cbd5e1"),
                                 go.Bar(x=xs, y=cmp_.sales_ton, name=T("Actual last 30 days"), marker_color="#0f766e")])
                fig.update_layout(barmode="group", height=320, title=T("Demand comparison: S&OP plan vs actual (tons)"), xaxis_tickangle=0)
                charts.show(fig)
            prices = get("manufacturer", "/marketing/prices")
            if ui.check(prices):
                pr = pd.DataFrame(prices)
                fig = go.Figure([go.Bar(x=pr.plant_id, y=pr.selling_price_idr_ton, name=T("Selling price"), marker_color="#1e3a5f"),
                                 go.Bar(x=pr.plant_id, y=pr.contribution_margin_idr_ton, name=T("Contribution margin"), marker_color="#0f766e")])
                fig.update_layout(barmode="group", height=320, title=T("Selling price and contribution margin (IDR per ton, restricted data)"))
                charts.show(fig)
                st.caption(T("Price and margin never leave this enterprise as raw values: the orchestrator receives only Eq. 14 grades."))

if "Operations" in tabs:
    with tabs["Operations"]:
        low = series[(series.low_stock) | (series.stockout_days < 3)]
        for r in low.itertuples():
            ui.alert(f"{T('Stock-out risk')}: {r.key}", f"{T('level')} {r.level_pct:.0%}, {T('usable')} {r.usable_ton:,.0f} t, "
                     f"{T('stock-out in')} {r.stockout_days:.1f} {T('days')}.", severity="critical")
        if low.empty:
            ui.alert(T("No low-stock alerts."), severity="info")
        c1, c2 = st.columns(2)
        fig = px.bar(series, x="plant_id", y="level_pct", color="cement_type", barmode="group", height=320, title=T("Live silo level by plant (dashed line: 25 % low-stock rule)"),
                     color_discrete_map=CEMENT)
        fig.add_hline(y=0.25, line_dash="dash", line_color="#dc2626")
        fig.update_layout(yaxis_tickformat=".0%", xaxis_title=None, yaxis_title=None)
        charts.show(fig, c1)
        inv = series.groupby("plant_id").usable_ton.sum().sort_values().reset_index()
        fig = px.bar(inv, x="usable_ton", y="plant_id", orientation="h", height=320, title=T("Usable stock by plant (tons)"), text="usable_ton",
                     color_discrete_sequence=["#0f766e"])
        fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside", cliponaxis=False)
        fig.update_layout(xaxis_title=None, yaxis_title=None, xaxis_range=[0, inv.usable_ton.max() * 1.15])
        charts.show(fig, c2)
        ui.section("Incoming shipments", "Deliveries already dispatched or at sea")
        if len(incoming):
            st.dataframe(charts.table(incoming.assign(eta_l=charts.when(incoming.eta), st_l=incoming.status.str.capitalize(),
                                                      src=incoming.source.str.capitalize()),
                                      {"plant_id": "Packing plant", "cement_type": "Cement type", "vessel": "Vessel", "quantity_ton": "Quantity (t)",
                                       "eta_l": "Arrives", "st_l": "Status", "src": "Source"}, {"quantity_ton": "{:,.0f}"}),
                         hide_index=True, use_container_width=True, height=charts.rows_height(len(incoming)))
        else:
            st.caption(T("No incoming shipments."))

if "Forecasting" in tabs:
    with tabs["Forecasting"]:
        m = get("manufacturer", "/forecast/metrics") or {}
        charts.kpis([("Champion model", "LightGBM", "quantile, pinball loss"), ("WAPE champion", f"{m.get('wape_champion', 0):.3f}", "backtest, synthetic"),
                     ("WAPE challenger", f"{m.get('wape_challenger', 0):.3f}", "TFT simulation mode", "warn"), ("WAPE ensemble", f"{m.get('wape_ensemble', 0):.3f}",
                     "selected" if m.get("ensemble_selected") else "not selected"), ("P10 to P90 coverage", f"{m.get('coverage_p10_p90', 0):.0%}", "target about 80 %")])
        st.caption(T("WAPE: weighted absolute percentage error, lower is better.") + " " + m.get("challenger", ""))
        fc = pd.DataFrame(get("manufacturer", "/forecast") or [])
        key = st.selectbox(T("Plant and cement type"), sorted((fc.plant_id + " " + fc.cement_type).unique()), index=4)
        p, t = key.rsplit(" ", 1)
        f = fc[(fc.plant_id == p) & (fc.cement_type == t)]
        fig = go.Figure([go.Scatter(x=f.date, y=f.p90, mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"),
                         go.Scatter(x=f.date, y=f.p10, mode="lines", fill="tonexty", fillcolor="#e0f2fe", line=dict(width=0), name=T("P10 to P90 range")),
                         go.Scatter(x=f.date, y=f.p50, mode="lines", line=dict(color="#0f766e", width=3), name=T("P50 (median)"))])
        fig.update_layout(height=340, title=f"{T('14-day daily demand forecast')} · {key} ({T('tons per day')})")
        charts.show(fig)

if "Silo Monitoring" in tabs:
    with tabs["Silo Monitoring"]:
        silos = pd.DataFrame(get("manufacturer", "/silos") or [])
        silos["read"] = charts.when(silos.last_reading)
        cc = st.column_config
        st.dataframe(silos[["silo_id", "plant_id", "cement_type", "capacity_ton", "dead_stock_ton", "level_pct", "read"]],
                     hide_index=True, use_container_width=True, height=charts.rows_height(len(silos)),
                     column_config={"silo_id": cc.TextColumn(T("Silo")), "plant_id": cc.TextColumn(T("Packing plant")), "cement_type": cc.TextColumn(T("Cement type")),
                                    "capacity_ton": cc.NumberColumn(T("Capacity (t)"), format="localized"),
                                    "dead_stock_ton": cc.NumberColumn(T("Dead stock (t)"), format="localized"),
                                    "level_pct": cc.ProgressColumn(T("Level"), format="percent", min_value=0, max_value=1),
                                    "read": cc.TextColumn(T("Last reading"))})
        st.caption(T("Readings come from simulated IIoT level transmitters."))
        ui.section("Silo level history", "Last 60 days, one line per silo")
        p = st.selectbox(T("Packing plant"), [x["plant_id"] for x in plants], index=2)
        hist = get("manufacturer", f"/silos/history?plant_id={p.replace(' ', '%20')}")
        if ui.check(hist):
            h = pd.DataFrame(hist)
            fig = px.line(h, x="date", y="level_pct", color="silo_id", height=320)
            fig.add_hline(y=0.25, line_dash="dash", line_color="#dc2626", annotation_text=T("25 % low-stock rule"), annotation_position="bottom left")
            fig.update_layout(yaxis_tickformat=".0%", yaxis_range=[0, 1], xaxis_title=None, yaxis_title=T("Silo level"))
            charts.show(fig)

if "Packing Plants" in tabs:
    with tabs["Packing Plants"]:
        t = series.merge(pri[["plant_id", "priority_score", "rank", "region"]], on="plant_id")
        q = st.text_input(T("Search plant or region"), "")
        if q:
            t = t[t.plant_id.str.contains(q, case=False) | t.region.str.contains(q, case=False)]
        t = t.assign(region=t.region.map(T)).sort_values("rank")
        cc = st.column_config
        st.dataframe(t[["rank", "plant_id", "region", "cement_type", "level_pct", "usable_ton", "daily_demand_p50", "days_of_cover", "stockout_days",
                        "priority_score", "incoming_ton"]], hide_index=True, use_container_width=True, height=charts.rows_height(len(t)),
                     column_config={"rank": cc.NumberColumn(T("Rank"), width=60), "plant_id": cc.TextColumn(T("Plant"), width=70),
                                    "region": cc.TextColumn(T("Region")), "cement_type": cc.TextColumn(T("Type"), width=60),
                                    "level_pct": cc.ProgressColumn(T("Silo level"), format="percent", min_value=0, max_value=1),
                                    "usable_ton": cc.NumberColumn(T("Usable (t)"), format="localized"),
                                    "daily_demand_p50": cc.NumberColumn(T("Demand per day (t)"), format="localized"),
                                    "days_of_cover": cc.NumberColumn(T("Days of cover"), format="%.1f"),
                                    "stockout_days": cc.NumberColumn(T("Stock-out (days)"), format="%.1f"),
                                    "priority_score": cc.NumberColumn(T("Priority"), format="%.2f"),
                                    "incoming_ton": cc.NumberColumn(T("Incoming (t)"), format="localized")})

if "Stock-out" in tabs:
    with tabs["Stock-out"]:
        so = series.sort_values("stockout_days", ascending=False)
        fig = go.Figure(go.Bar(x=so.stockout_days, y=so.key, orientation="h", text=so.stockout_days, texttemplate="%{text:.1f}", textposition="outside",
                               cliponaxis=False, marker_color=[charts.tone(d, 3, 7) for d in so.stockout_days]))
        fig.add_vline(x=3, line_dash="dash", line_color="#dc2626", annotation_text=T("3 days"), annotation_position="top")
        fig.update_layout(height=460, title=T("Days until usable stock reaches zero"), xaxis_range=[0, so.stockout_days.max() * 1.12])
        charts.show(fig)
        st.caption(T("Red: under 3 days. Amber: under 7 days. Method: ARIMA(1,0,0) on daily silo drawdown, averaged with the P50 forecast, plus planned deliveries (proposal Eq. 9 to 10)."))
        ui.section("Priority grades per plant", "Eq. 14 grades from 1 to 5; a higher grade means supply sooner")
        g = pri[["plant_id", "priority_score", "stockout_days", "endurance_days", "forecast_demand"]].copy()
        grades = pd.DataFrame([p["grades"] for p in pri.to_dict("records")])
        gt = pd.concat([g, grades.add_prefix("g_")], axis=1).sort_values("priority_score", ascending=False)
        st.dataframe(charts.table(gt, {"plant_id": "Plant", "priority_score": "Priority", "stockout_days": "Stock-out (days)", "endurance_days": "Endurance (days)",
                                       "forecast_demand": "Forecast demand (t)", "g_stockout_days": "Grade: stock-out", "g_endurance_days": "Grade: endurance",
                                       "g_forecast_demand": "Grade: demand", "g_selling_price": "Grade: price", "g_contribution_margin": "Grade: margin"},
                                  {"priority_score": "{:.2f}", "stockout_days": "{:.1f}", "endurance_days": "{:.1f}", "forecast_demand": "{:,.0f}"}),
                     hide_index=True, use_container_width=True, height=charts.rows_height(len(gt)))

if "Agents" in tabs:
    with tabs["Agents"]:
        agents_panel.render("manufacturer", {"Stock Monitoring": "/agents/stock-monitoring/run", "ML Forecasting": "/agents/ml-forecasting/run",
                                             "Demand & Priority": "/agents/demand-priority/run"})

if "Decision History" in tabs:
    with tabs["Decision History"]:
        d = pd.DataFrame(get("orchestrator", "/decisions") or [])
        if len(d):
            d = d.assign(at=charts.when(d.created), sc=d.scenario.str.replace("_", " ").str.capitalize(),
                         by=d.get("decided_by", pd.Series("", index=d.index)).fillna(""),
                         dec=charts.when(d.get("decided_at", pd.Series("", index=d.index))))
            st.dataframe(charts.table(d, {"id": "Decision", "at": "Created", "sc": "Scenario", "action": "Action", "status": "Status", "priority": "Priority",
                                          "by": "Decided by", "dec": "Decided at"}),
                         hide_index=True, use_container_width=True, height=charts.rows_height(min(len(d), 15)))
        else:
            st.info(T("No decisions yet."))
