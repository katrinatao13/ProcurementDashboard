"""
pages/1_Spend_Forecast.py
---------------------------
Interactive spend forecast cockpit.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import procurement_data as pdat

st.set_page_config(page_title="Spend Forecast", page_icon="🏭", layout="wide")
pdat.inject_theme()
pdat.render_data_sidebar()

try:
    open_pos, planned = pdat.get_data()
except Exception as e:
    st.error(f"Source data could not be loaded: {e}")
    st.stop()

pdat.page_header(
    "Spend Forecast",
    "Adjust the assumptions below to evaluate committed and planned procurement exposure.",
    badge="Live",
)

# ----------------------------------------------------------------------------
# CONTROLS
# ----------------------------------------------------------------------------
pdat.section_header("Forecast Parameters")

c1, c2, c3, c4, c5, c6 = st.columns([1, 1, 1, 1.4, 1.4, 1.2])

with c1:
    horizon = st.selectbox("Forecast Horizon (Days)", [30, 60, 90, 180], index=2)
with c2:
    date_basis = st.radio("Date Basis", ["Need Date", "Projected Pay Date"], horizontal=False)
with c3:
    grain = st.radio("Time Grouping", ["Week", "Month", "Quarter"], horizontal=False)
with c4:
    all_suppliers = sorted(set(open_pos["vendor"]).union(set(planned["vendor"])))
    sel_suppliers = st.multiselect("Supplier Filter", all_suppliers, default=[])
with c5:
    all_buyers = sorted(set(open_pos["buyer"]).union(set(planned["buyer"])))
    sel_buyers = st.multiselect("Buyer Filter", all_buyers, default=[])
with c6:
    include_planned = st.toggle("Include Planned Spend", value=True)

budget_target = st.slider(
    "Monthly Budget Target ($)", min_value=0, max_value=3_000_000,
    value=1_000_000, step=50_000, format="$%d",
)

date_col = "need_date" if date_basis == "Need Date" else "cash_date"

combined, f_committed, f_planned = pdat.combined_spend(
    open_pos, planned, date_col, horizon, sel_suppliers, sel_buyers, include_planned,
)

# ----------------------------------------------------------------------------
# SUMMARY METRICS
# ----------------------------------------------------------------------------
pdat.section_header("Summary")

committed_total = f_committed["open_value"].sum()
planned_total = f_planned["open_value"].sum() if include_planned else 0.0
total_exposure = committed_total + planned_total

n_months = max(horizon / 30.0, 1)
monthly_run_rate = total_exposure / n_months
budget_band = monthly_run_rate - budget_target
over_under_pct = (budget_band / budget_target * 100) if budget_target else 0

priced_planned = f_planned.loc[f_planned.get("is_priced", pd.Series(dtype=bool)) == True, "order_qty"].sum() if include_planned and len(f_planned) else 0
total_planned_qty = f_planned["order_qty"].sum() if include_planned and len(f_planned) else 0
pricing_coverage = (priced_planned / total_planned_qty * 100) if total_planned_qty else 100.0

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Committed Spend", f"${committed_total:,.0f}",
          help="Open PO value remaining within the selected horizon and filters.")
k2.metric("Planned Spend (Est.)", f"${planned_total:,.0f}",
          help="Estimated value of planned orders within the selected horizon, using historical average unit price where available.")
k3.metric("Total Exposure", f"${total_exposure:,.0f}",
          help="Committed spend plus estimated planned spend within the selected horizon.")
k4.metric(
    "Variance to Monthly Target",
    f"{'+' if budget_band >= 0 else ''}{over_under_pct:,.0f}%",
    delta=f"${budget_band:,.0f}/mo",
    delta_color="inverse",
    help="Average monthly run rate over the selected horizon, compared to the budget target above.",
)
k5.metric("Planned Forecast Confidence", f"{pricing_coverage:,.0f}% · {pdat.confidence_label(pricing_coverage)}",
          help="Share of planned order quantity with a matched historical unit price. Lower coverage means the planned spend estimate is less reliable.")

st.markdown("---")


# ----------------------------------------------------------------------------
# SPEND VISUALIZATION
# ----------------------------------------------------------------------------
def period_key(s: pd.Series) -> pd.Series:
    if grain == "Week":
        return s.dt.to_period("W").apply(lambda p: p.start_time)
    if grain == "Quarter":
        return s.dt.to_period("Q").apply(lambda p: p.start_time)
    return s.dt.to_period("M").apply(lambda p: p.start_time)


pdat.section_header("Spend Exposure Over Time")

left, right = st.columns([2.1, 1])

with left:
    st.markdown("**Spend by Period**")
    if combined.empty:
        st.info("No spend falls within the selected filters and horizon.")
    else:
        combined["period"] = period_key(combined[date_col])
        pivot = (
            combined.groupby(["period", "category"])["open_value"]
            .sum()
            .reset_index()
        )
        periods = sorted(pivot["period"].unique())
        n_periods = max(len(periods), 1)
        if grain == "Week":
            target_per_period = budget_target / (30 / 7)
        elif grain == "Quarter":
            target_per_period = budget_target * 3
        else:
            target_per_period = budget_target

        fig = go.Figure()
        for cat, color in [("Committed", pdat.DEEP_ROSE), ("Planned", pdat.GOLD)]:
            sub = pivot[pivot["category"] == cat]
            sub = (
                sub.set_index("period")["open_value"]
                .reindex(periods, fill_value=0)
                .reset_index()
            )
            fig.add_trace(go.Bar(
                x=sub["period"], y=sub["open_value"], name=cat,
                marker_color=color,
            ))
        fig.add_trace(go.Scatter(
            x=periods, y=[target_per_period] * n_periods,
            mode="lines", name="Budget Target",
            line=dict(color=pdat.DANGER, dash="dash", width=2),
        ))
        fig.update_layout(
            barmode="stack",
            plot_bgcolor="white", paper_bgcolor="white",
            legend=dict(orientation="h", y=1.12),
            margin=dict(l=10, r=10, t=10, b=10),
            height=380,
            yaxis_title="Spend ($)",
            font=dict(color=pdat.INK),
        )
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("**Cumulative Exposure**")
        cum = pivot.groupby("period")["open_value"].sum().reindex(periods, fill_value=0).cumsum()
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=periods, y=cum.values, mode="lines+markers", fill="tozeroy",
            line=dict(color=pdat.MED_ROSE, width=3),
        ))
        fig2.update_layout(
            plot_bgcolor="white", paper_bgcolor="white",
            margin=dict(l=10, r=10, t=10, b=10), height=220,
            yaxis_title="Cumulative Spend ($)",
            font=dict(color=pdat.INK),
        )
        st.plotly_chart(fig2, use_container_width=True)

with right:
    st.markdown("**Spend by Month**")
    if combined.empty:
        st.info("No data available.")
    else:
        monthly = combined.copy()
        monthly["month"] = monthly[date_col].dt.to_period("M").apply(lambda p: p.start_time)
        m = monthly.groupby("month")["open_value"].sum().sort_index()
        for month, val in m.items():
            ratio = val / m.max() if m.max() else 0
            bar_color = pdat.DANGER if val > budget_target else pdat.SAGE
            st.markdown(
                f"""
                <div style="margin-bottom:8px;">
                  <div style="display:flex; justify-content:space-between; font-size:0.82rem; color:{pdat.WARM_TAUPE};">
                    <span>{month.strftime('%b %Y')}</span><span>${val:,.0f}</span>
                  </div>
                  <div style="background:{pdat.PALE_BLUSH}; border-radius:5px; height:10px;">
                    <div style="background:{bar_color}; width:{ratio*100:.0f}%; height:10px; border-radius:5px;"></div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

st.markdown("---")

# ----------------------------------------------------------------------------
# KEY INDICATORS
# ----------------------------------------------------------------------------
pdat.section_header("Key Indicators")
i1, i2, i3, i4, i5 = st.columns(5)

if not combined.empty:
    monthly_tot = combined.copy()
    monthly_tot["month"] = monthly_tot[date_col].dt.to_period("M").apply(lambda p: p.start_time)
    month_sum = monthly_tot.groupby("month")["open_value"].sum().sort_values(ascending=False)
    top_month = month_sum.index[0].strftime("%B %Y") if len(month_sum) else "—"
    top_month_val = month_sum.iloc[0] if len(month_sum) else 0

    supplier_sum = combined.groupby("vendor")["open_value"].sum().sort_values(ascending=False)
    top_supplier = supplier_sum.index[0] if len(supplier_sum) else "—"
    top_supplier_val = supplier_sum.iloc[0] if len(supplier_sum) else 0

    buyer_sum = combined.groupby("buyer")["open_value"].sum().sort_values(ascending=False)
    top_buyer = buyer_sum.index[0] if len(buyer_sum) else "—"
    top_buyer_val = buyer_sum.iloc[0] if len(buyer_sum) else 0
else:
    top_month, top_month_val = "—", 0
    top_supplier, top_supplier_val = "—", 0
    top_buyer, top_buyer_val = "—", 0

past_due_committed = open_pos.loc[open_pos["is_past_due"], "open_value"].sum()
unpriced_qty_pct = 100 - pricing_coverage

with i1:
    st.markdown(f"""<div class="insight-card"><div class="insight-title">Highest-Exposure Period</div>
        <div class="insight-value">{top_month}</div>
        <div class="insight-sub">${top_month_val:,.0f} in exposure</div></div>""", unsafe_allow_html=True)
with i2:
    st.markdown(f"""<div class="insight-card"><div class="insight-title">Largest Supplier Exposure</div>
        <div class="insight-value">{top_supplier}</div>
        <div class="insight-sub">${top_supplier_val:,.0f}</div></div>""", unsafe_allow_html=True)
with i3:
    st.markdown(f"""<div class="insight-card"><div class="insight-title">Largest Buyer Exposure</div>
        <div class="insight-value">{top_buyer}</div>
        <div class="insight-sub">${top_buyer_val:,.0f}</div></div>""", unsafe_allow_html=True)
with i4:
    st.markdown(f"""<div class="insight-card"><div class="insight-title">Past-Due Committed Spend</div>
        <div class="insight-value">${past_due_committed:,.0f}</div>
        <div class="insight-sub">Need date has already passed</div></div>""", unsafe_allow_html=True)
with i5:
    st.markdown(f"""<div class="insight-card"><div class="insight-title">Unpriced Planned Orders</div>
        <div class="insight-value">{unpriced_qty_pct:,.0f}%</div>
        <div class="insight-sub">Of planned quantity has no price history</div></div>""", unsafe_allow_html=True)

st.markdown("---")

# ----------------------------------------------------------------------------
# DETAIL VIEWS
# ----------------------------------------------------------------------------
pdat.section_header("Detail Views")
tab_sup, tab_buy, tab_planned, tab_open = st.tabs(
    ["By Supplier", "By Buyer", "Planned Orders", "Open PO Lines"]
)

with tab_sup:
    if combined.empty:
        st.info("No data available for the current filters.")
    else:
        sup_tbl = (
            combined.groupby(["vendor", "category"])["open_value"].sum()
            .unstack(fill_value=0).reset_index()
        )
        sup_tbl["Total"] = sup_tbl.select_dtypes("number").sum(axis=1)
        sup_tbl = sup_tbl.sort_values("Total", ascending=False)
        pdat.display_table(sup_tbl)

with tab_buy:
    if combined.empty:
        st.info("No data available for the current filters.")
    else:
        buy_tbl = (
            combined.groupby(["buyer", "category"])["open_value"].sum()
            .unstack(fill_value=0).reset_index()
        )
        buy_tbl["Total"] = buy_tbl.select_dtypes("number").sum(axis=1)
        buy_tbl = buy_tbl.sort_values("Total", ascending=False)
        pdat.display_table(buy_tbl)

with tab_planned:
    if f_planned.empty:
        st.info("No planned orders fall within this window, or planned spend is excluded.")
    else:
        show = f_planned[["part_id", "description", "buyer", "vendor", "need_date",
                           "order_qty", "est_unit_price", "open_value", "is_priced"]].sort_values(
            "open_value", ascending=False
        )
        pdat.display_table(show)

with tab_open:
    if f_committed.empty:
        st.info("No open PO lines fall within this window.")
    else:
        show = f_committed[["po_number", "part_id", "buyer", "vendor", "need_date",
                             "cash_date", "order_qty", "received_qty", "unit_price",
                             "open_value"]].sort_values("open_value", ascending=False)
        pdat.display_table(show)

st.markdown("---")
with st.expander("Export Data"):
    csv = combined.to_csv(index=False).encode("utf-8")
    st.download_button("Download Filtered Spend (CSV)", csv, "spend_export.csv", "text/csv")
