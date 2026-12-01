"""Enterprise 4: Supplier & Procurement (PROTOTYPE EXTENSION, synthetic)."""
import pandas as pd
import plotly.express as px
import streamlit as st

import agents_panel
import charts
import ui
from client import get
from i18n import T

ui.guard("supplier")
ui.header("Supplier & Procurement", "Raw material stock, supplier reliability and purchase orders. Prototype extension beyond the original proposal")

mats = get("supplier", "/materials")
if not ui.check(mats):
    st.stop()
m = pd.DataFrame(mats)
s = pd.DataFrame(get("supplier", "/suppliers") or [])
n_sup = s.groupby("MATERIAL_CODE").SUPPLIER_ID.nunique() if len(s) else pd.Series(dtype=int)
m["suppliers"] = m.material_code.map(n_sup).fillna(0).astype(int)
m["single"] = m.suppliers.le(1).map({True: T("Yes"), False: ""})
# ponytail: the API caps days of supply at 90 when supplier inflow covers daily use (stock is not falling)
m["dos_l"] = [T("90+ days") if d >= 90 else f"{d:.1f}" for d in m.days_of_supply]
SINGLE = " · " + T("single source")
m["risk_l"] = m.risk.map(T).str.capitalize() + m.suppliers.le(1).map({True: SINGLE, False: ""})
m["crit_l"] = m.critical.map({True: T("Yes"), False: ""})
mat_name = dict(zip(m.material_code, m.material))
s["material"] = s.MATERIAL_CODE.map(mat_name).fillna(s.MATERIAL_CODE)
s["single"] = s.MATERIAL_CODE.map(n_sup).le(1).map({True: T("Yes"), False: ""}) if len(s) else ""
s["risk_l"] = s.RISK_FLAG.map(T).str.capitalize() + s.single.eq(T("Yes")).map({True: SINGLE, False: ""})
SUP_COLS = {"SUPPLIER_ID": "Supplier ID", "SUPPLIER_NAME": "Supplier", "material": "Material", "CAPACITY_PER_DAY": "Capacity per day",
            "AVAILABILITY_PCT": "Availability (%)", "OTIF_PCT": "OTIF (%)", "LEAD_TIME_DAYS": "Lead time (days)", "single": "Single supplier", "risk_l": "Risk flag"}
WIDE = {T("Material"): st.column_config.Column(width=190), T("Risk flag"): st.column_config.Column(width=170), T("Risk"): st.column_config.Column(width=150)}
COVER_NOTE = T("Coverage = available supplier capacity / daily use, capped at 100 %. Days of supply shows 90+ when supplier inflow covers daily use, "
               "because stock is then not falling; on-hand days counts stock alone without new deliveries.")
tabs = st.tabs(["Supplier Overview", "Raw Material Inventory", "Procurement Orders", "Supplier Performance", "Supply Availability", "Procurement Risk", "Agents"])

with tabs[0]:
    ui.kpis([("Suppliers", len(s), "8 active"), ("Materials", len(m), "clinker, gypsum, ..."), (T("Single-supplier materials"), int(m.suppliers.le(1).sum()),
              T("one supplier only"), "warn" if m.suppliers.le(1).any() else "good"), ("Disrupted", int((s.RISK_FLAG == "disrupted").sum()), "suppliers",
              "bad" if (s.RISK_FLAG == "disrupted").any() else "good"), ("Lowest coverage", f"{m.supply_coverage.min():.0%}", "supply vs daily use",
              "bad" if m.supply_coverage.min() < 0.9 else "good")])
    st.dataframe(charts.table(s, SUP_COLS, {"CAPACITY_PER_DAY": "{:,.0f}", "AVAILABILITY_PCT": "{:.0f}", "OTIF_PCT": "{:.1f}", "LEAD_TIME_DAYS": "{:.0f}"}),
                 hide_index=True, use_container_width=True, column_config=WIDE)
    st.caption(T("Single source: only one supplier delivers this material, so any disruption at that supplier stops supply. "
                 "The supplier itself can still be running normally."))

with tabs[1]:
    fig = px.bar(m, x="material", y="on_hand_days", height=330, title=T("On-hand stock in days of use (no new deliveries)"), color_discrete_sequence=["#0f766e"],
                 text="on_hand_days", labels={"on_hand_days": T("Days"), "material": T("Material")})
    fig.update_traces(texttemplate="%{text:.1f}", textposition="outside")
    fig.update_layout(xaxis_title=None)
    charts.show(fig)
    st.dataframe(charts.table(m, {"material_code": "Code", "material": "Material", "on_hand": "On hand", "daily_use": "Daily use",
                                  "on_hand_days": "On-hand days", "supply_coverage": "Supply coverage", "dos_l": "Days of supply",
                                  "suppliers": "Suppliers", "single": "Single supplier", "crit_l": "Critical for production", "risk_l": "Risk"},
                              {"on_hand": "{:,.0f}", "daily_use": "{:,.0f}", "supply_coverage": "{:.0%}", "suppliers": "{:.0f}"}),
                 hide_index=True, use_container_width=True, column_config=WIDE)
    st.caption(COVER_NOTE)

with tabs[2]:
    po = get("supplier", "/purchase-orders")
    if ui.check(po):
        po = pd.DataFrame(po)
        stt = st.multiselect("Status", sorted(po.STATUS.unique()), default=sorted(po.STATUS.unique()))
        po = po[po.STATUS.isin(stt)].assign(material=lambda x: x.MATERIAL_CODE.map(mat_name).fillna(x.MATERIAL_CODE),
                                            supplier=lambda x: x.SUPPLIER_ID.map(dict(zip(s.SUPPLIER_ID, s.SUPPLIER_NAME))).fillna(x.SUPPLIER_ID),
                                            st_l=lambda x: x.STATUS.map(T).str.capitalize())
        st.dataframe(charts.table(po, {"PO_NO": "PO number", "supplier": "Supplier", "material": "Material", "QTY": "Quantity", "PO_DATE": "PO date",
                                       "DUE_DATE": "Due date", "st_l": "Status"}, {"QTY": "{:,.0f}"}), hide_index=True, use_container_width=True)

with tabs[3]:
    fig = px.scatter(s, x="LEAD_TIME_DAYS", y="OTIF_PCT", text="SUPPLIER_NAME", color="material", size="CAPACITY_PER_DAY", height=360,
                     title="Supplier performance: OTIF vs lead time", hover_name="SUPPLIER_NAME",
                     labels={"LEAD_TIME_DAYS": T("Lead time (days)"), "OTIF_PCT": T("OTIF (%)"), "material": T("Material"), "CAPACITY_PER_DAY": T("Capacity per day")})
    fig.update_traces(textposition="top center", textfont_size=10)
    charts.show(fig)

with tabs[4]:
    fig = px.bar(m, x="material", y="supply_coverage", height=320, title="Supply coverage (available supplier capacity / daily use)",
                 color="supply_coverage", color_continuous_scale=["#dc2626", "#d97706", "#16a34a"], range_color=[0, 1.2])
    fig.add_hline(y=0.9, line_dash="dash", line_color="#dc2626", annotation_text="0.9 alert")
    fig.update_layout(coloraxis_showscale=False, yaxis_tickformat=".0%", xaxis_title=None, yaxis_title=T("Supply coverage"))
    charts.show(fig)
    st.caption(COVER_NOTE)

with tabs[5]:
    for x in m.itertuples():
        fn = {"high": st.error, "medium": st.warning}.get(x.risk, st.success)
        fn(f"{x.material}: {T('risk')} {T(x.risk)} · {T('coverage')} {x.supply_coverage:.0%} · {T('days of supply')} {x.dos_l} · "
           f"{T('on-hand days')} {x.on_hand_days:.1f}" + (f" · {T('critical for production')}" if x.critical else "")
           + (f" · {T('single supplier')}" if x.suppliers <= 1 else ""))

with tabs[6]:
    agents_panel.render("supplier", {"Procurement Agent": "/agents/procurement/run"})
