"""
pages/3_Open_POs.py
----------------------
Searchable, filterable register of all open purchase order lines.
"""

import pandas as pd
import streamlit as st
import procurement_data as pdat

st.set_page_config(page_title="Open Purchase Orders", page_icon="🏭", layout="wide")
pdat.inject_theme()
pdat.render_data_sidebar()

try:
    open_pos, planned = pdat.get_data()
except Exception as e:
    st.error(f"Source data could not be loaded: {e}")
    st.stop()

pdat.page_header(
    "Open Purchase Orders",
    "Search and filter the complete register of open purchase order lines.",
    badge="Live",
)

pdat.section_header("Search and Filter")
c1, c2, c3 = st.columns([1.6, 1, 1])
with c1:
    search = st.text_input("Search PO Number, Part, or Supplier", placeholder="e.g. 261270, AERALL, 0001631")
with c2:
    buyers = st.multiselect("Buyer", sorted(open_pos["buyer"].unique()))
with c3:
    vendors = st.multiselect("Supplier", sorted(open_pos["vendor"].unique()))

quick_filter = st.radio(
    "Quick Filter",
    ["None", "Past Due", "High Value", "Due This Week", "Missing Receipt"],
    horizontal=True,
)

view = open_pos.copy()
if search:
    s = search.upper()
    mask = (
        view["po_number"].str.upper().str.contains(s, na=False)
        | view["part_id"].astype(str).str.upper().str.contains(s, na=False)
        | view["vendor"].str.upper().str.contains(s, na=False)
    )
    view = view[mask]
if buyers:
    view = view[view["buyer"].isin(buyers)]
if vendors:
    view = view[view["vendor"].isin(vendors)]

if quick_filter == "Past Due":
    view = view[view["is_past_due"]]
elif quick_filter == "High Value":
    high_value_threshold = open_pos["open_value"].quantile(0.90)
    view = view[view["open_value"] >= high_value_threshold]
elif quick_filter == "Due This Week":
    week_end = pdat.TODAY + pd.Timedelta(days=7)
    view = view[(view["need_date"] >= pdat.TODAY) & (view["need_date"] <= week_end)]
elif quick_filter == "Missing Receipt":
    view = view[(view["received_qty"] == 0) & (view["order_qty"] > 0)]

pdat.section_header("Summary")
k1, k2, k3 = st.columns(3)
k1.metric("Matching Lines", f"{len(view):,}",
          help="Number of open PO lines matching the current search and filters.")
k2.metric("Matching Open Value", f"${view['open_value'].sum():,.0f}",
          help="Total open dollar value across the matching PO lines.")
k3.metric("Past-Due Value", f"${view.loc[view['is_past_due'], 'open_value'].sum():,.0f}",
          help="Open dollar value among matching lines where the need date has already passed.")

st.markdown("---")
pdat.section_header("Purchase Order Lines")
pdat.display_table(
    view[["po_number", "part_id", "buyer", "vendor", "order_date", "need_date",
          "cash_date", "order_qty", "received_qty", "unit_price", "open_value",
          "is_past_due"]]
    .sort_values("open_value", ascending=False)
)

with st.expander("Export This View"):
    csv = view.to_csv(index=False).encode("utf-8")
    st.download_button("Download Open PO Lines (CSV)", csv, "open_po_lines.csv", "text/csv")
