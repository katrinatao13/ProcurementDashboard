"""
app.py
------
Procurement Operations Platform — Executive Overview.

Run with:
    streamlit run app.py
"""

import streamlit as st
import procurement_data as pdat

st.set_page_config(
    page_title="Procurement Operations Platform",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

pdat.inject_theme()
pdat.render_data_sidebar()

try:
    open_pos, planned = pdat.get_data()
except Exception as e:
    st.error(f"Source data could not be loaded: {e}")
    st.info("Provide both source files in the sidebar to continue.")
    st.stop()

# ----------------------------------------------------------------------------
# HEADER
# ----------------------------------------------------------------------------
now_str = pdat.TODAY.strftime("%B %d, %Y")
pdat.page_header(
    "Procurement Operations Platform",
    f"GSP Precision · Production Control and Purchasing · Data as of {now_str}",
    badge="Live",
)

# ----------------------------------------------------------------------------
# TOP-LINE METRICS (90-day window, all suppliers/buyers, planned included)
# ----------------------------------------------------------------------------
pdat.section_header("90-Day Exposure Summary")

combined, f_committed, f_planned = pdat.combined_spend(
    open_pos, planned, date_col="need_date", horizon_days=90,
)

committed_total = f_committed["open_value"].sum()
planned_total = f_planned["open_value"].sum()
total_exposure = committed_total + planned_total
past_due_total = open_pos.loc[open_pos["is_past_due"], "open_value"].sum()

if not combined.empty:
    monthly = combined.copy()
    monthly["month"] = monthly["need_date"].dt.to_period("M").apply(lambda p: p.start_time)
    month_sum = monthly.groupby("month")["open_value"].sum().sort_values(ascending=False)
    top_month = month_sum.index[0].strftime("%B %Y") if len(month_sum) else "—"
    supplier_sum = combined.groupby("vendor")["open_value"].sum().sort_values(ascending=False)
    top_supplier = supplier_sum.index[0] if len(supplier_sum) else "—"
else:
    top_month, top_supplier = "—", "—"

priced_qty = f_planned.loc[f_planned["is_priced"], "order_qty"].sum() if len(f_planned) else 0
total_planned_qty = f_planned["order_qty"].sum() if len(f_planned) else 0
pricing_coverage = (priced_qty / total_planned_qty * 100) if total_planned_qty else 100.0

k1, k2, k3, k4 = st.columns(4)
k1.metric("Open Commitments (90d)", f"${committed_total:,.0f}",
          help="Total dollar value remaining on open purchase orders with a need date in the next 90 days.")
k2.metric("Estimated Planned Spend (90d)", f"${planned_total:,.0f}",
          help="Estimated dollar value of planned (not yet released) orders, using historical average unit price where available.")
k3.metric("Total Exposure (90d)", f"${total_exposure:,.0f}",
          help="Open commitments plus estimated planned spend over the next 90 days.")
k4.metric("Past-Due Commitments", f"${past_due_total:,.0f}",
          help="Open PO value where the need date has already passed, across all open commitments (not limited to 90 days).")

st.markdown("")

# ----------------------------------------------------------------------------
# EXECUTIVE SUMMARY: key takeaways + narrative
# ----------------------------------------------------------------------------
pdat.section_header("Executive Summary")

budget_target = st.number_input(
    "Monthly Budget Target ($)",
    min_value=0, value=1_000_000, step=50_000, format="%d",
    help="Used to calculate the run-rate comparison below.",
)

n_months = 3  # 90-day window
monthly_run_rate = total_exposure / n_months
budget_band = monthly_run_rate - budget_target

top_month_val = month_sum.iloc[0] if not combined.empty and len(month_sum) else 0
top_supplier_val = supplier_sum.iloc[0] if not combined.empty and len(supplier_sum) else 0
top_supplier_pct = (top_supplier_val / total_exposure * 100) if total_exposure else 0
unpriced_pct = 100 - pricing_coverage

bullets = []
if total_exposure > 0 and top_month != "—":
    over_text = (
        f"is projected to exceed the monthly target by **${budget_band:,.0f}**"
        if budget_band > 0 else
        f"is tracking **${abs(budget_band):,.0f}** under the monthly target"
    )
    bullets.append(f"Average monthly spend over the next 90 days {over_text} (target: ${budget_target:,.0f}/mo).")
if top_month != "—":
    bullets.append(f"**{top_month}** is the highest-exposure month, at ${top_month_val:,.0f}.")
if top_supplier != "—":
    bullets.append(f"**{top_supplier}** represents **{top_supplier_pct:,.0f}%** of total 90-day exposure.")
if unpriced_pct > 0:
    bullets.append(f"**{unpriced_pct:,.0f}%** of planned order quantity has no matched pricing history.")
if past_due_total > 0:
    bullets.append(f"**${past_due_total:,.0f}** is currently past due on committed purchase orders.")

left, right = st.columns([1, 1.3])

with left:
    st.markdown("**Key Takeaways**")
    if bullets:
        for b in bullets:
            st.markdown(f"- {b}")
    else:
        st.info("No spend falls within the next 90 days under the current data.")

with right:
    st.markdown("**Summary**")
    if total_exposure > 0 and top_month != "—":
        direction = "exceed" if budget_band > 0 else "remain under"
        story = (
            f"Procurement currently has **${committed_total:,.0f}** in committed spend and "
            f"**${planned_total:,.0f}** in estimated planned releases over the next 90 days, "
            f"for **${total_exposure:,.0f}** in total exposure. **{top_month}** is projected to be "
            f"the highest-exposure month, driven in part by **{top_supplier}** "
            f"(**{top_supplier_pct:,.0f}%** of total exposure). At the current run rate, spend is "
            f"projected to **{direction}** the ${budget_target:,.0f}/mo target by approximately "
            f"**${abs(budget_band):,.0f}**. Historical pricing covers **{pricing_coverage:,.0f}%** of "
            f"planned demand, leaving **{unpriced_pct:,.0f}%** requiring manual pricing review"
            + (f", and **${past_due_total:,.0f}** is past due on open commitments." if past_due_total > 0 else ".")
        )
    else:
        story = "No spend falls within the next 90 days under the current data to summarize."
    st.markdown(
        f'<div class="insight-card"><div class="insight-sub" style="font-size:0.92rem; line-height:1.55;">{story}</div></div>',
        unsafe_allow_html=True,
    )

st.markdown("---")

# ----------------------------------------------------------------------------
# MODULE NAVIGATION
# ----------------------------------------------------------------------------
pdat.section_header("Platform Modules")

nav_items = [
    ("Spend Forecast", "Live", "Interactive forecast cockpit. Adjust horizon, budget target, "
     "and filters to evaluate committed and planned exposure over time."),
    ("Suppliers", "Live", "Supplier-level spend rollup with drill-in detail: open exposure, "
     "planned exposure, and delivery timing."),
    ("Open Purchase Orders", "Live", "Searchable, filterable register of all open PO lines, "
     "by buyer, supplier, need date, or part."),
    ("Planned Orders", "Live", "Planned releases by part, with estimated spend and "
     "pricing-confidence indicators."),
    ("Platform Roadmap", "Planned", "Phased implementation plan for upcoming modules: "
     "supplier management, receiving workflows, scorecards, and analytics."),
]

cols = st.columns(2)
for idx, (title, status, desc) in enumerate(nav_items):
    cls = "badge-live" if status == "Live" else "badge-planned"
    with cols[idx % 2]:
        st.markdown(
            f"""<div class="nav-card">
            <div class="nav-card-title">{title}<span class="badge {cls}">{status}</span></div>
            <div class="nav-card-sub">{desc}</div></div>""",
            unsafe_allow_html=True,
        )

st.caption("Navigate between modules using the sidebar. Data sources are shared across the platform.")
