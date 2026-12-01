"""Enterprise 3: Distribution (PROTOTYPE EXTENSION, synthetic)."""
import pandas as pd
import plotly.express as px
import streamlit as st

import agents_panel
import charts
import ui
from client import get
from i18n import T

ui.guard("distribution")
ui.header("Distribution", "Distributor stock, orders and fill rate per region. Prototype extension beyond the original proposal. Unit: 50 kg bags, 20 bags = 1 t")

regions = get("distribution", "/regions")
if not ui.check(regions):
    st.stop()
r = pd.DataFrame(regions)
if "at_risk" not in r:  # older backend without the combined flag: same rule as the Distribution Agent
    r["at_risk"] = r.below_safety | (r.days_of_stock < 3) | (r.fill_rate.fillna(1) < 0.5)
RULE = T("A region is at risk when any one of three rules holds: stock below safety stock, under 3 days of stock, or order fill rate under 50 %. "
          "The reason column shows which rule applies.")


def bags(n):
    """Bags with tonnes in brackets (50 kg bags, 20 per tonne)."""
    return f"{n:,.0f} {T('bags')} ({n / 20:,.0f} t)"


def reasons(x):
    out = [T("below safety stock")] if x.below_safety else []
    if x.days_of_stock < 3:
        out.append(f"{x.days_of_stock:.1f} {T('days of stock')}")
    if x.fill_rate is not None and x.fill_rate == x.fill_rate and x.fill_rate < 0.5:
        out.append(f"{T('fill rate')} {x.fill_rate:.0%}")
    return ", ".join(out)


r["reason"] = [reasons(x) for x in r.itertuples()]
REGION_COLS = {"region_name": "Region", "served_by_plant": "Served by", "stock_bags": "Stock (bags)", "safety_stock_bags": "Safety stock (bags)",
               "daily_offtake_bags": "Daily offtake (bags)", "open_order_bags": "Open orders (bags)", "fill_rate": "Fill rate",
               "days_of_stock": "Days of stock", "risk": "At risk", "reason": "Reason"}
orders = pd.DataFrame(get("distribution", "/orders") or [])
tabs = st.tabs(["Regional Inventory", "Distributor Orders", "Regional Demand", "Order Fulfillment", "Distribution Performance", "Stock Alerts", "Agents"])

with tabs[0]:
    ui.kpis([("Regions", len(r), "served by 9 plants"), ("Distributor stock", f"{r.stock_bags.sum():,} {T('bags')}", f"({r.stock_bags.sum() / 20:,.0f} t)"),
             ("Daily offtake", f"{r.daily_offtake_bags.sum():,} {T('bags')}", f"({r.daily_offtake_bags.sum() / 20:,.0f} t) " + T("per day")),
             (T("Regions at risk"), int(r.at_risk.sum()), T("reason per region in the table"), "bad" if r.at_risk.any() else "good"),
             ("Below safety stock", int(r.below_safety.sum()), T("of") + f" {len(r)} " + T("regions"), "warn" if r.below_safety.any() else "good")])
    st.caption(RULE)
    bars = r.rename(columns={"stock_bags": T("Stock"), "safety_stock_bags": T("Safety stock")})
    fig = px.bar(bars, x="region_name", y=[T("Stock"), T("Safety stock")], barmode="group", height=330, title="Distributor stock vs safety stock (bags)",
                 color_discrete_sequence=["#0f766e", "#cbd5e1"])
    fig.update_layout(xaxis_title=None, yaxis_title=None, legend=dict(orientation="h", title=None))
    charts.show(fig)
    yes = {True: T("Yes"), False: ""}
    st.dataframe(charts.table(r.assign(risk=r.at_risk.map(yes)).sort_values("fill_rate"), REGION_COLS,
                              {"fill_rate": "{:.0%}", "stock_bags": "{:,.0f}", "safety_stock_bags": "{:,.0f}", "daily_offtake_bags": "{:,.0f}",
                               "open_order_bags": "{:,.0f}"}), hide_index=True, use_container_width=True, height=charts.rows_height(len(r)))

with tabs[1]:
    stt = st.multiselect("Status", sorted(orders.status.unique()), default=sorted(orders.status.unique()))
    o = orders[orders.status.isin(stt)].merge(r[["region_code", "region_name"]], on="region_code", how="left").assign(st_l=lambda x: x.status.str.capitalize())
    st.dataframe(charts.table(o, {"order_no": "Order", "dist_code": "Distributor", "region_name": "Region", "order_date": "Order date", "due_date": "Due date",
                                  "qty_bags": "Ordered (bags)", "fulfilled_bags": "Fulfilled (bags)", "st_l": "Status"},
                              {"qty_bags": "{:,.0f}", "fulfilled_bags": "{:,.0f}"}), hide_index=True, use_container_width=True)

with tabs[2]:
    d = pd.DataFrame(get("distribution", "/demand") or [])
    d = d.merge(r[["region_code", "region_name"]], on="region_code")
    fig = px.line(d, x="week", y="demand_bags", color="region_name", height=360, title="Regional weekly demand (bags)")
    charts.show(fig)

with tabs[3]:
    fig = px.bar(r.sort_values("fill_rate"), x="fill_rate", y="region_name", orientation="h", height=340, title="Order fill rate by region",
                 color="fill_rate", color_continuous_scale=["#dc2626", "#d97706", "#16a34a"], range_color=[0, 1])
    fig.add_vline(x=0.5, line_dash="dash", line_color="#dc2626", annotation_text=T("50 % risk threshold"))
    fig.update_layout(xaxis_tickformat=".0%", coloraxis_showscale=False, yaxis_title=None, xaxis_title=T("Fill rate"))
    charts.show(fig)

with tabs[4]:
    ui.kpis([("Average fill rate", f"{r.fill_rate.mean():.0%}", "fulfilled / ordered"), ("Open order volume", f"{r.open_order_bags.sum():,} {T('bags')}", f"({r.open_order_bags.sum() / 20:,.0f} t) " + T("unfulfilled")),
             ("Median days of stock", f"{r.days_of_stock.median():.1f}", "at distributors")])
    fig = px.scatter(r, x="days_of_stock", y="fill_rate", size="open_order_bags", text="served_by_plant", hover_name="region_name", height=330,
                     title="Days of stock vs fill rate",
                     labels={"days_of_stock": T("Days of stock"), "fill_rate": T("Fill rate"), "open_order_bags": T("Open orders (bags)"), "served_by_plant": T("Served by")})
    fig.update_traces(textposition="middle right", textfont_size=10)
    fig.update_layout(yaxis_tickformat=".0%")
    charts.show(fig)

with tabs[5]:
    st.caption(RULE)
    risk = r[r.at_risk].sort_values("fill_rate")
    if risk.empty:
        st.success("No regional stock alerts.")
    for x in risk.itertuples():
        st.warning(f"{x.region_name} ({T('served by')} {x.served_by_plant}): {T('at risk because of')} {x.reason}. "
                   f"{T('Stock')} {bags(x.stock_bags)}, {T('safety stock')} {bags(x.safety_stock_bags)}, {x.days_of_stock} {T('days of stock')}, "
                   f"{T('open orders')} {bags(x.open_order_bags)}.")

with tabs[6]:
    agents_panel.render("distribution", {"Distribution Agent": "/agents/distribution/run"})
