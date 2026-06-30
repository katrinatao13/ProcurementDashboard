"""
pages/5_Implementation_Plan.py
---------------------------------
Phased implementation plan for the Procurement Operations Platform.
"""

import pandas as pd
import streamlit as st

import procurement_data as pdat

st.set_page_config(page_title="Implementation Plan", page_icon="🏭", layout="wide")
pdat.inject_theme()
pdat.render_data_sidebar()

pdat.page_header(
    "Platform Roadmap: Implementation Plan",
    "Phased delivery plan for the Procurement Operations Platform, from current capability "
    "through full analytics and ERP integration.",
)

st.markdown(
    """
The platform currently operates as a working forecasting and visibility tool covering open
purchase orders and planned demand. The phases below outline how additional capability —
already partially developed during this internship — can be incorporated into the same
platform on a defined sequence.
"""
)

st.markdown("---")


def render_phase(title: str, status_badge: str, summary: str, rows: list):
    st.markdown(f'<div class="section-header">{title}'
                f'<span class="badge {status_badge}" style="margin-left:10px;">'
                f'{"Live" if status_badge == "badge-live" else "Planned"}</span></div>',
                unsafe_allow_html=True)
    st.markdown(f'<div style="color:{pdat.WARM_TAUPE}; font-size:0.88rem; margin-bottom:10px;">{summary}</div>',
                unsafe_allow_html=True)
    df = pd.DataFrame(rows, columns=["Capability", "Business Value", "Status",
                                      "Required Data / Source System", "Owner / Function"])
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.markdown("")


# ----------------------------------------------------------------------------
# PHASE 1: CURRENT MVP
# ----------------------------------------------------------------------------
render_phase(
    "Phase 1: Current MVP",
    "badge-live",
    "Deployed and in use. Provides spend visibility and supplier/PO drill-down across "
    "committed and planned procurement activity.",
    [
        ["Spend Forecast Cockpit", "Gives leadership a forward view of committed and planned "
         "spend against a configurable budget target.", "Live",
         "Open PO export; MRP Planned Orders export", "Production Control / Purchasing"],
        ["Supplier Spend Rollup", "Identifies supplier concentration and exposure for "
         "negotiation and risk review.", "Live",
         "Open PO export; Planned Orders export", "Purchasing"],
        ["Open PO Register", "Single searchable source of truth for open commitments, "
         "replacing manual filtering in Excel.", "Live", "Open PO export", "Purchasing"],
        ["Planned Order Visibility", "Surfaces upcoming demand and flags where pricing is "
         "not yet established.", "Live", "MRP Planned Orders export", "Production Control"],
    ],
)

# ----------------------------------------------------------------------------
# PHASE 2: OPERATIONAL WORKFLOWS
# ----------------------------------------------------------------------------
render_phase(
    "Phase 2: Operational Workflows",
    "badge-planned",
    "Extends the platform from spend visibility into day-to-day procurement and receiving "
    "operations. Source documentation for this phase is already complete.",
    [
        ["Material Receiving Discrepancy Workflow", "Standardizes discrepancy triage and "
         "resolution, reducing cycle time and manual email coordination.", "Prototype",
         "QMS documentation set (DM-MD-001, REF-MD-001, WI-MD-001/002)", "Quality / Receiving"],
        ["Past-Due Exception Alerts", "Proactively flags committed orders that have passed "
         "their need date, before they affect production.", "Planned",
         "Open PO export (need date vs. current date)", "Purchasing"],
        ["Automated Vendor Communication", "Standardizes and schedules recurring supplier "
         "follow-up for at-risk orders.", "Planned",
         "Open PO export; supplier contact data", "Purchasing"],
    ],
)

# ----------------------------------------------------------------------------
# PHASE 3: SUPPLIER MANAGEMENT
# ----------------------------------------------------------------------------
render_phase(
    "Phase 3: Supplier Management",
    "badge-planned",
    "Builds supplier-facing capability on top of the existing supplier spend view, "
    "supporting qualification, onboarding, and performance management.",
    [
        ["Supplier Information Management", "Centralizes supplier records and "
         "qualification status, replacing fragmented tracking.", "Planned",
         "Supplier master data; qualification records", "Supply Chain"],
        ["Supplier Scorecards", "Tracks on-time delivery and price stability by supplier, "
         "extending the on-time delivery analysis completed this summer "
         "(64.5% of open lines showed schedule push-outs, averaging approximately 99 days).",
         "Prototype", "Open PO export; Visual ERP historical due dates", "Supply Chain"],
        ["Supplier Onboarding Workflow", "Standardizes new supplier setup and documentation "
         "requirements.", "Planned", "Supplier master data", "Supply Chain"],
    ],
)

# ----------------------------------------------------------------------------
# PHASE 4: ANALYTICS & ERP INTEGRATION
# ----------------------------------------------------------------------------
render_phase(
    "Phase 4: Analytics & ERP Integration",
    "badge-planned",
    "Moves the platform from periodic file uploads to live system connectivity, and adds "
    "deeper analytical views for ongoing performance management.",
    [
        ["Power BI Analytics Layer", "Adds commodity, buyer, and trend analysis views for "
         "ongoing operational review.", "Prototype",
         "Open PO and Planned Orders data via SharePoint connector", "Production Control"],
        ["Direct ERP Connectivity", "Replaces manual file exports with a live connection, "
         "removing upload steps and reducing data latency.", "Planned",
         "Visual ERP / Factory Twin system access", "IT / Supply Chain"],
        ["Cash Flow Forecasting", "Extends the forecast cockpit using projected payment "
         "dates rather than need dates, for finance-facing cash planning.", "Planned",
         "Open PO export (payment terms); AP system", "Finance / Purchasing"],
    ],
)

st.markdown("---")
st.markdown(
    """
**Current status:** Phase 1 is deployed and in active use. Phase 2 source documentation
(Material Receiving Discrepancy workflow) is complete and reviewed, making it the
lowest-effort next addition to the platform.
"""
)
