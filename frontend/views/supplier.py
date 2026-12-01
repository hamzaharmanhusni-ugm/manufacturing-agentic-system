"""Enterprise 4: Supplier & Procurement (PROTOTYPE EXTENSION, synthetic)."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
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
tabs = st.tabs([T(x) for x in ["Supplier Overview", "Raw Material Inventory", "Procurement Orders", "Supplier Performance", "Supply Availability",
                                 "Procurement Risk", "Agents"]])

with tabs[0]:
    weak = m.sort_values("supply_coverage").iloc[0]
    singles = m[m.suppliers.le(1)]
    ui.alert(f"{T('Lowest supply coverage')}: {T(weak.material)} {weak.supply_coverage:.0%}" if weak.supply_coverage < 1
             else T("Supplier capacity covers daily use for every material"),
             (f"{len(singles)} {T('materials depend on a single supplier')}: " + ", ".join(T(x) for x in singles.material) + ".") if len(singles) else "",
             severity="critical" if weak.supply_coverage < 0.9 else "info")
    charts.kpis([("Suppliers", len(s), f"{int((s.RISK_FLAG != 'disrupted').sum())} {T('active')}"), ("Materials", len(m), "raw materials and packaging"), (T("Single-supplier materials"), int(m.suppliers.le(1).sum()),
              T("one supplier only"), "warn" if m.suppliers.le(1).any() else "good"), ("Disrupted", int((s.RISK_FLAG == "disrupted").sum()), "suppliers",
              "bad" if (s.RISK_FLAG == "disrupted").any() else "good"), ("Lowest coverage", f"{m.supply_coverage.min():.0%}", "supply vs daily use",
              "bad" if m.supply_coverage.min() < 0.9 else "good")])
    st.dataframe(charts.table(s, SUP_COLS, {"CAPACITY_PER_DAY": "{:,.0f}", "AVAILABILITY_PCT": "{:.0f}", "OTIF_PCT": "{:.1f}", "LEAD_TIME_DAYS": "{:.0f}"}),
                 hide_index=True, use_container_width=True, column_config=WIDE, height=charts.rows_height(len(s)))
    st.caption(T("Single source: only one supplier delivers this material, so any disruption at that supplier stops supply. "
                 "The supplier itself can still be running normally."))

with tabs[1]:
    fig = px.bar(m, x="material", y="on_hand_days", height=330, title=T("On-hand stock in days of use (no new deliveries)"), color_discrete_sequence=["#0f766e"],
                 text="on_hand_days", labels={"on_hand_days": T("Days"), "material": T("Material")})
    fig.update_traces(texttemplate="%{text:.1f}", textposition="outside")
    fig.update_layout(xaxis_title=None, yaxis_range=[0, m.on_hand_days.max() * 1.18])
    charts.show(fig)
    st.dataframe(charts.table(m, {"material_code": "Code", "material": "Material", "on_hand": "On hand", "daily_use": "Daily use",
                                  "on_hand_days": "On-hand days", "supply_coverage": "Supply coverage", "dos_l": "Days of supply",
                                  "suppliers": "Suppliers", "single": "Single supplier", "crit_l": "Critical for production", "risk_l": "Risk"},
                              {"on_hand": "{:,.0f}", "daily_use": "{:,.0f}", "supply_coverage": "{:.0%}", "suppliers": "{:.0f}"}),
                 hide_index=True, use_container_width=True, column_config=WIDE, height=charts.rows_height(len(m)))
    st.caption(COVER_NOTE)

with tabs[2]:
    po = get("supplier", "/purchase-orders")
    if ui.check(po):
        po = pd.DataFrame(po)
        stt = st.multiselect(T("Status"), sorted(po.STATUS.unique()), default=sorted(po.STATUS.unique()), format_func=lambda x: T(x).capitalize())
        po = po[po.STATUS.isin(stt)].assign(material=lambda x: x.MATERIAL_CODE.map(mat_name).fillna(x.MATERIAL_CODE),
                                            supplier=lambda x: x.SUPPLIER_ID.map(dict(zip(s.SUPPLIER_ID, s.SUPPLIER_NAME))).fillna(x.SUPPLIER_ID),
                                            st_l=lambda x: x.STATUS.map(T).str.capitalize())
        st.dataframe(charts.table(po, {"PO_NO": "PO number", "supplier": "Supplier", "material": "Material", "QTY": "Quantity", "PO_DATE": "PO date",
                                       "DUE_DATE": "Due date", "st_l": "Status"}, {"QTY": "{:,.0f}"}), hide_index=True, use_container_width=True,
                     height=charts.rows_height(min(len(po), 20)))

with tabs[3]:
    # ponytail: one colour, the label carries supplier and material; colour-per-material was a six-hue rainbow that said nothing new
    sp = s.assign(lbl=s.SUPPLIER_NAME.str.replace("Supplier ", "", regex=False) + " · " + s.material.map(T))
    sp = sp.sort_values(["LEAD_TIME_DAYS", "OTIF_PCT"])
    pos = ["middle right" if i % 2 == 0 else "middle left" for i in range(len(sp))]
    fig = px.scatter(sp, x="LEAD_TIME_DAYS", y="OTIF_PCT", text="lbl", height=380, hover_name="SUPPLIER_NAME", color_discrete_sequence=["#0f766e"],
                     title=T("Supplier performance: on time in full vs lead time"),
                     labels={"LEAD_TIME_DAYS": T("Lead time (days)"), "OTIF_PCT": T("OTIF (%)")})
    fig.update_traces(textposition=pos, textfont_size=11, marker=dict(size=12))
    fig.update_layout(xaxis_range=[sp.LEAD_TIME_DAYS.min() - 1, sp.LEAD_TIME_DAYS.max() + 1.2])
    charts.show(fig)
    st.caption(T("Best suppliers sit top left: high OTIF and a short lead time. OTIF: share of orders delivered on time and in full."))

with tabs[4]:
    fig = go.Figure(go.Bar(x=m.material.map(T), y=m.supply_coverage, text=m.supply_coverage, texttemplate="%{text:.0%}", textposition="outside",
                           cliponaxis=False, marker_color=[charts.tone(c, 0.9, 1.0) for c in m.supply_coverage]))
    fig.add_hline(y=0.9, line_dash="dash", line_color="#dc2626", annotation_text=T("90 % alert level"), annotation_position="bottom left")
    fig.update_layout(height=330, title=T("Supply coverage (available supplier capacity / daily use)"),
                      yaxis=dict(tickformat=".0%", range=[0, 1.2], title=T("Supply coverage")))
    charts.show(fig)
    st.caption(COVER_NOTE)

with tabs[5]:
    hi = m[m.risk.isin(["high", "medium"])]
    if len(hi):
        for x in hi.itertuples():
            ui.alert(f"{T(x.material)}: {T('risk')} {T(x.risk)}", f"{T('coverage')} {x.supply_coverage:.0%}, {T('on-hand days')} {x.on_hand_days:.1f}.",
                     severity="critical" if x.risk == "high" else "warning")
    else:
        ui.alert(T("All materials are at low risk"), T("Supplier capacity covers daily use for every material."), severity="info")
    order = {"high": 0, "medium": 1}
    rows = [[T(x.material), T(x.risk).capitalize(), f"{x.supply_coverage:.0%}", x.dos_l, f"{x.on_hand_days:.1f}",
             "; ".join(([T("Critical for production")] if x.critical else []) + ([T("Single supplier")] if x.suppliers <= 1 else [])) or "-"]
            for x in sorted(m.itertuples(), key=lambda x: (order.get(x.risk, 2), x.supply_coverage))]
    charts.rich([T("Material"), T("Risk"), T("Coverage"), T("Days of supply"), T("On-hand days"), T("Watch points")], rows, num=(2, 3, 4))
    st.caption(COVER_NOTE)

with tabs[6]:
    agents_panel.render("supplier", {"Procurement Agent": "/agents/procurement/run"})
