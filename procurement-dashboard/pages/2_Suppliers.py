"""
pages/2_Suppliers.py
----------------------
Supplier-level spend rollup and detail drill-in.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import procurement_data as pdat

st.set_page_config(page_title="Suppliers", page_icon="🏭", layout="wide")
pdat.inject_theme()
pdat.render_data_sidebar()

try:
    open_pos, planned = pdat.get_data()
except Exception as e:
    st.error(f"Source data could not be loaded: {e}")
    st.stop()

pdat.page_header(
    "Suppliers",
    "Review open exposure, planned spend, and delivery performance by supplier.",
    badge="Live",
)

# ----------------------------------------------------------------------------
# ROLLUP
# ----------------------------------------------------------------------------
pdat.section_header("Supplier Summary")

committed_roll = open_pos.groupby("vendor").agg(
    committed_spend=("open_value", "sum"),
    open_lines=("po_number", "nunique"),
    past_due_spend=("open_value", lambda s: s[open_pos.loc[s.index, "is_past_due"]].sum()),
).reset_index()

planned_roll = planned.groupby("vendor").agg(
    planned_spend=("open_value", "sum"),
    planned_lines=("part_id", "count"),
).reset_index()

rollup = pd.merge(committed_roll, planned_roll, on="vendor", how="outer").fillna(0)
rollup["total_exposure"] = rollup["committed_spend"] + rollup["planned_spend"]
rollup = rollup.sort_values("total_exposure", ascending=False)
rollup = rollup.rename(columns={"vendor": "Supplier"})

search = st.text_input("Search Suppliers", placeholder="Enter a supplier name")
view = rollup[rollup["Supplier"].str.contains(search.upper(), na=False)] if search else rollup

pdat.display_table(view)

st.markdown("---")

# ----------------------------------------------------------------------------
# SUPPLIER DETAIL
# ----------------------------------------------------------------------------
pdat.section_header("Supplier Detail")
supplier_options = rollup["Supplier"].tolist()
if not supplier_options:
    st.info("No supplier data is currently available.")
    st.stop()

selected = st.selectbox("Select Supplier", supplier_options)

sup_open = open_pos[open_pos["vendor"] == selected]
sup_planned = planned[planned["vendor"] == selected]

d1, d2, d3, d4 = st.columns(4)
d1.metric("Open Spend", f"${sup_open['open_value'].sum():,.0f}",
          help="Total open PO value for this supplier, across all need dates.")
d2.metric("Planned Spend (Est.)", f"${sup_planned['open_value'].sum():,.0f}",
          help="Estimated planned order value for this supplier, using historical average unit price where available.")
d3.metric("Open PO Lines", f"{sup_open['po_number'].nunique():,}",
          help="Count of distinct open purchase orders with this supplier.")
d4.metric("Past-Due Spend", f"${sup_open.loc[sup_open['is_past_due'], 'open_value'].sum():,.0f}",
          help="Open PO value where the need date has already passed.")

st.markdown(f"""<div class="insight-card">
    <div class="insight-title">{selected}</div>
    <div class="insight-sub">
        {sup_open['part_id'].nunique()} distinct parts on order ·
        {sup_open['buyer'].nunique()} buyer(s) involved ·
        earliest open need date: {sup_open['need_date'].min().strftime('%b %d, %Y') if sup_open['need_date'].notna().any() else '—'}
    </div></div>""", unsafe_allow_html=True)

left, right = st.columns(2)

with left:
    st.markdown("**Open Spend Timeline**")
    if sup_open.empty:
        st.info("No open PO lines for this supplier.")
    else:
        tl = sup_open.dropna(subset=["need_date"]).copy()
        tl["month"] = tl["need_date"].dt.to_period("M").apply(lambda p: p.start_time)
        m = tl.groupby("month")["open_value"].sum().sort_index()
        fig = go.Figure(go.Bar(x=m.index, y=m.values, marker_color=pdat.DEEP_ROSE))
        fig.update_layout(
            plot_bgcolor="white", paper_bgcolor="white",
            margin=dict(l=10, r=10, t=10, b=10), height=260,
            yaxis_title="Spend ($)", font=dict(color=pdat.INK),
        )
        st.plotly_chart(fig, use_container_width=True)

with right:
    st.markdown("**Buyer Mix**")
    if sup_open.empty:
        st.info("No buyer data for this supplier.")
    else:
        bm = sup_open.groupby("buyer")["open_value"].sum().sort_values(ascending=False)
        fig = go.Figure(go.Pie(labels=bm.index, values=bm.values, hole=0.5,
                                marker_colors=[pdat.DEEP_ROSE, pdat.MED_ROSE, pdat.GOLD, pdat.SAGE, pdat.WARM_TAUPE]))
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=260, font=dict(color=pdat.INK))
        st.plotly_chart(fig, use_container_width=True)

st.markdown("**Open PO Lines**")
if sup_open.empty:
    st.info("No open PO lines.")
else:
    pdat.display_table(
        sup_open[["po_number", "part_id", "buyer", "need_date", "cash_date",
                  "order_qty", "received_qty", "unit_price", "open_value"]]
        .sort_values("open_value", ascending=False)
    )

st.markdown("**Planned Orders**")
if sup_planned.empty:
    st.info("No planned orders for this supplier.")
else:
    pdat.display_table(
        sup_planned[["part_id", "description", "buyer", "need_date",
                     "order_qty", "est_unit_price", "open_value", "is_priced"]]
        .sort_values("open_value", ascending=False)
    )
