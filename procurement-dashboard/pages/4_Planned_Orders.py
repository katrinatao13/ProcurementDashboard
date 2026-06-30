"""
pages/4_Planned_Orders.py
----------------------------
Planned releases by part, with estimated spend and pricing-confidence indicators.
"""

import plotly.graph_objects as go
import streamlit as st

import procurement_data as pdat

st.set_page_config(page_title="Planned Orders", page_icon="🏭", layout="wide")
pdat.inject_theme()
pdat.render_data_sidebar()

try:
    open_pos, planned = pdat.get_data()
except Exception as e:
    st.error(f"Source data could not be loaded: {e}")
    st.stop()

pdat.page_header(
    "Planned Orders",
    "Review not-yet-released planned demand, with estimated spend and pricing confidence.",
    badge="Live",
)

pdat.section_header("Search and Filter")
c1, c2, c3 = st.columns([1.4, 1, 1])
with c1:
    search = st.text_input("Search Part or Description", placeholder="e.g. 0000012, RD AMS5732")
with c2:
    buyers = st.multiselect("Buyer", sorted(planned["buyer"].unique()))
with c3:
    pricing_filter = st.selectbox("Pricing Status", ["All", "Priced Only", "Unpriced Only"])

view = planned.copy()
if search:
    s = search.upper()
    mask = (
        view["part_id"].astype(str).str.upper().str.contains(s, na=False)
        | view["description"].astype(str).str.upper().str.contains(s, na=False)
    )
    view = view[mask]
if buyers:
    view = view[view["buyer"].isin(buyers)]
if pricing_filter == "Priced Only":
    view = view[view["is_priced"]]
elif pricing_filter == "Unpriced Only":
    view = view[~view["is_priced"]]

total_qty = view["order_qty"].sum()
priced_qty = view.loc[view["is_priced"], "order_qty"].sum()
coverage = (priced_qty / total_qty * 100) if total_qty else 100.0

pdat.section_header("Summary")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Planned Lines", f"{len(view):,}",
          help="Number of planned order lines matching the current search and filters.")
k2.metric("Estimated Planned Spend", f"${view['open_value'].sum():,.0f}",
          help="Estimated dollar value of matching planned orders, using historical average unit price where available.")
k3.metric("Forecast Confidence", f"{coverage:,.0f}% · {pdat.confidence_label(coverage)}",
          help="Share of planned order quantity with a matched historical unit price. Lower confidence means the spend estimate is less reliable.")
k4.metric("Unpriced Lines", f"{(~view['is_priced']).sum():,}",
          help="Count of planned order lines with no matched historical price.")

if coverage < 50:
    st.warning(
        f"Only {coverage:,.0f}% of planned quantity has a matched historical price. "
        "The estimated planned spend total above likely understates true exposure and "
        "should be treated as a floor, not a forecast, until additional pricing is sourced "
        "(for example, from supplier LTAs or the quoting system)."
    )

st.markdown("---")

pdat.section_header("Planned Spend by Period")
left, right = st.columns([2, 1])
with left:
    st.markdown("**Planned Releases by Month**")
    if view.empty or view["need_date"].isna().all():
        st.info("No dated planned orders match the current filters.")
    else:
        tl = view.dropna(subset=["need_date"]).copy()
        tl["month"] = tl["need_date"].dt.to_period("M").apply(lambda p: p.start_time)
        m = tl.groupby("month")["open_value"].sum().sort_index()
        fig = go.Figure(go.Bar(x=m.index, y=m.values, marker_color=pdat.GOLD))
        fig.update_layout(
            plot_bgcolor="white", paper_bgcolor="white",
            margin=dict(l=10, r=10, t=10, b=10), height=300,
            yaxis_title="Estimated Spend ($)", font=dict(color=pdat.INK),
        )
        st.plotly_chart(fig, use_container_width=True)

with right:
    st.markdown("**Pricing Confidence**")
    fig = go.Figure(go.Pie(
        labels=["Priced", "Unpriced"],
        values=[priced_qty, max(total_qty - priced_qty, 0)],
        hole=0.55,
        marker_colors=[pdat.SAGE, pdat.DANGER],
    ))
    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=300, font=dict(color=pdat.INK))
    st.plotly_chart(fig, use_container_width=True)

pdat.section_header("Planned Order Detail")
pdat.display_table(
    view[["part_id", "description", "buyer", "vendor", "need_date", "release_date",
          "order_qty", "est_unit_price", "open_value", "is_priced"]]
    .sort_values("open_value", ascending=False)
)

with st.expander("Export This View"):
    csv = view.to_csv(index=False).encode("utf-8")
    st.download_button("Download Planned Orders (CSV)", csv, "planned_orders.csv", "text/csv")
