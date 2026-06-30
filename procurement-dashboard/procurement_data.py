"""
procurement_data.py
--------------------
Shared data layer for the Procurement Operations Platform.

All pages import from this module so file loading, cleaning, pricing
estimation, filtering, and presentation conventions (headers, cards,
column labels) live in exactly one place.
"""

from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import streamlit as st

# ----------------------------------------------------------------------------
# BRAND / THEME
# ----------------------------------------------------------------------------
DEEP_ROSE = "#8C4A52"
MED_ROSE = "#B9707A"
PALE_BLUSH = "#F3DEE0"
WARM_TAUPE = "#6E5C56"
CREAM = "#FBF4EE"
SAGE = "#9CAF88"
GOLD = "#C9A24B"
DANGER = "#B9534A"
INK = "#2E2A28"

PO_FILE_DEFAULT = "PURCHASING_OUTSTANDING_POS__13_Weeks_.xlsx"
PLANNED_FILE_DEFAULT = "Planned_Orders_-_Purchasing_06222026.xlsx"

TODAY = pd.Timestamp(datetime(2026, 6, 22))  # data snapshot date


def inject_theme():
    st.markdown(
        f"""
        <style>
        .stApp {{ background-color: {CREAM}; }}
        div[data-testid="stMetric"] {{
            background-color: white;
            border: 1px solid {PALE_BLUSH};
            border-radius: 8px;
            padding: 14px 16px 10px 16px;
            box-shadow: 0 1px 2px rgba(0,0,0,0.04);
        }}
        div[data-testid="stMetricLabel"] {{ color: {WARM_TAUPE}; font-weight: 600;
            font-size: 0.82rem; text-transform: uppercase; letter-spacing: 0.02em; }}
        div[data-testid="stMetricValue"] {{ color: {INK}; }}

        .page-title {{ color: {INK}; font-size: 1.7rem; font-weight: 700; margin-bottom: 2px; }}
        .page-subtitle {{ color: {WARM_TAUPE}; font-size: 0.95rem; margin-bottom: 18px; }}
        .section-header {{ color: {INK}; font-size: 1.05rem; font-weight: 700;
            margin-top: 6px; margin-bottom: 10px; border-bottom: 1px solid {PALE_BLUSH};
            padding-bottom: 6px; }}

        .insight-card {{
            background-color: white;
            border: 1px solid {PALE_BLUSH};
            border-left: 4px solid {MED_ROSE};
            border-radius: 6px;
            padding: 14px 16px;
            margin-bottom: 10px;
        }}
        .insight-title {{ color: {WARM_TAUPE}; font-size: 0.76rem; font-weight: 700;
            text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 4px; }}
        .insight-value {{ color: {DEEP_ROSE}; font-size: 1.25rem; font-weight: 700; }}
        .insight-sub {{ color: {WARM_TAUPE}; font-size: 0.82rem; margin-top: 2px; }}

        .nav-card {{
            background-color: white;
            border: 1px solid {PALE_BLUSH};
            border-radius: 8px;
            padding: 16px 18px;
            margin-bottom: 12px;
        }}
        .nav-card-title {{ color: {INK}; font-size: 1.0rem; font-weight: 700; }}
        .nav-card-sub {{ color: {WARM_TAUPE}; font-size: 0.85rem; margin-top: 4px; }}

        .status-card {{
            background-color: white;
            border: 1px solid {PALE_BLUSH};
            border-radius: 8px;
            padding: 16px 18px;
            margin-bottom: 14px;
        }}
        .status-card-title {{ color: {INK}; font-size: 1.0rem; font-weight: 700;
            display: flex; align-items: center; gap: 8px; }}
        .status-card-body {{ color: {WARM_TAUPE}; font-size: 0.85rem; margin-top: 6px; line-height: 1.5; }}
        .status-row {{ display: flex; justify-content: space-between; font-size: 0.82rem;
            padding: 3px 0; border-bottom: 1px dotted {PALE_BLUSH}; }}
        .status-row span:first-child {{ color: {WARM_TAUPE}; font-weight: 600; }}
        .status-row span:last-child {{ color: {INK}; }}

        .badge {{
            display: inline-block; font-size: 0.68rem; font-weight: 700;
            text-transform: uppercase; letter-spacing: 0.03em;
            padding: 2px 9px; border-radius: 10px; margin-left: 8px;
        }}
        .badge-live {{ background-color: #E4EEDD; color: #4B6043; }}
        .badge-prototype {{ background-color: #F3E6D9; color: #8C5A2B; }}
        .badge-planned {{ background-color: #EDEDED; color: {WARM_TAUPE}; }}

        h1, h2, h3, h4 {{ color: {INK}; }}
        .block-container {{ padding-top: 1.6rem; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_header(title: str, subtitle: str = "", badge: str = None):
    """Renders a consistent page title / subtitle block used across every page."""
    badge_html = ""
    if badge:
        cls = {"Live": "badge-live", "Prototype": "badge-prototype", "Planned": "badge-planned"}.get(badge, "badge-planned")
        badge_html = f'<span class="badge {cls}">{badge}</span>'
    st.markdown(f'<div class="page-title">{title}{badge_html}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="page-subtitle">{subtitle}</div>', unsafe_allow_html=True)


def section_header(text: str):
    st.markdown(f'<div class="section-header">{text}</div>', unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# BUSINESS-FRIENDLY COLUMN LABELS
# ----------------------------------------------------------------------------
COLUMN_LABELS = {
    "po_number": "PO Number",
    "part_id": "Part Number",
    "description": "Description",
    "buyer": "Buyer",
    "vendor": "Supplier",
    "order_date": "Order Date",
    "need_date": "Need Date",
    "release_date": "Release Date",
    "cash_date": "Projected Pay Date",
    "order_qty": "Order Quantity",
    "received_qty": "Received Quantity",
    "unit_price": "Unit Price",
    "est_unit_price": "Estimated Unit Price",
    "ext_cost": "Extended Cost",
    "open_value": "Open Value ($)",
    "is_priced": "Pricing Available",
    "is_past_due": "Past Due",
    "category": "Spend Category",
    "commodity": "Commodity",
    "Supplier": "Supplier",
    "committed_spend": "Committed Spend ($)",
    "planned_spend": "Planned Spend ($)",
    "total_exposure": "Total Exposure ($)",
    "open_lines": "Open PO Lines",
    "planned_lines": "Planned Order Lines",
    "past_due_spend": "Past-Due Spend ($)",
}


def display_table(df: pd.DataFrame, **kwargs):
    """Renders a dataframe with business-friendly column headers."""
    renamed = df.rename(columns=COLUMN_LABELS)
    st.dataframe(renamed, use_container_width=True, hide_index=True, **kwargs)


# ----------------------------------------------------------------------------
# LOADERS (cached on file identity)
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_open_pos(file) -> pd.DataFrame:
    df = pd.read_excel(file, sheet_name="PURCHASING_OUTSTANDING_POS", header=1)
    df.columns = [str(c).strip() for c in df.columns]
    rename = {
        "BUYER": "buyer",
        "PO": "po_number",
        "VENDOR": "vendor",
        "ORDER DATE": "order_date",
        "DESIRED DATE": "need_date",
        "PART": "part_id",
        "ORDER QTY": "order_qty",
        "RECEIVED QTY": "received_qty",
        "UNIT PRICE": "unit_price",
        "EXT COST": "ext_cost",
        "PROJ PAY DATE": "cash_date",
        "TERMS NET DAYS": "terms_days",
    }
    df = df.rename(columns=rename)
    keep = ["buyer", "po_number", "vendor", "order_date", "need_date", "part_id",
            "order_qty", "received_qty", "unit_price", "ext_cost", "cash_date",
            "terms_days"]
    df = df[[c for c in keep if c in df.columns]].copy()

    df["order_qty"] = pd.to_numeric(df["order_qty"], errors="coerce").fillna(0)
    df["received_qty"] = pd.to_numeric(df["received_qty"], errors="coerce").fillna(0)
    df["ext_cost"] = pd.to_numeric(df["ext_cost"], errors="coerce").fillna(0)
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").fillna(0)
    df["need_date"] = pd.to_datetime(df["need_date"], errors="coerce")
    df["cash_date"] = pd.to_datetime(df["cash_date"], errors="coerce")
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")

    remaining_frac = np.where(
        df["order_qty"] > 0,
        (df["order_qty"] - df["received_qty"]).clip(lower=0) / df["order_qty"],
        1.0,
    )
    df["open_value"] = df["ext_cost"] * remaining_frac
    df = df[df["open_value"] > 0].copy()
    df["buyer"] = df["buyer"].fillna("Unassigned").astype(str).str.upper().str.strip()
    df["vendor"] = df["vendor"].fillna("Unknown Supplier").astype(str).str.upper().str.strip()
    df["po_number"] = df["po_number"].astype(str).str.strip()
    df["category"] = "Committed"
    df["is_past_due"] = (df["need_date"].notna()) & (df["need_date"] < TODAY)
    return df


@st.cache_data(show_spinner=False)
def load_planned_orders(file) -> pd.DataFrame:
    df = pd.read_excel(file, sheet_name="Planned Orders", header=0)
    df.columns = [str(c).strip() for c in df.columns]
    rename = {
        "Part ID": "part_id",
        "Description": "description",
        "Want Date": "need_date",
        "Rel Date": "release_date",
        "Qty to Order": "order_qty",
        "Buyer ID": "buyer",
        "Pref Vendor": "vendor",
        "Commodity": "commodity",
    }
    df = df.rename(columns=rename)
    keep = ["part_id", "description", "need_date", "release_date", "order_qty",
            "buyer", "vendor", "commodity"]
    df = df[[c for c in keep if c in df.columns]].copy()
    df = df[df["part_id"].astype(str).str.strip() != "Part ID"]
    df["order_qty"] = pd.to_numeric(df["order_qty"], errors="coerce").fillna(0)
    df["need_date"] = pd.to_datetime(df["need_date"], errors="coerce")
    df["release_date"] = pd.to_datetime(df["release_date"], errors="coerce")
    df["buyer"] = df["buyer"].fillna("Unassigned").astype(str).str.upper().str.strip()
    df["vendor"] = df["vendor"].fillna("Unknown Supplier").astype(str).str.upper().str.strip()
    df = df[df["order_qty"] > 0].copy()
    return df


def estimate_planned_pricing(planned: pd.DataFrame, open_pos: pd.DataFrame) -> pd.DataFrame:
    """Estimate $ value of planned orders using historical avg unit price per
    part from open PO history. Parts with no price history are flagged."""
    price_lookup = (
        open_pos[open_pos["unit_price"] > 0]
        .groupby("part_id")["unit_price"].mean()
    )
    planned = planned.copy()
    planned["est_unit_price"] = planned["part_id"].map(price_lookup)
    planned["is_priced"] = planned["est_unit_price"].notna()
    planned["est_unit_price"] = planned["est_unit_price"].fillna(0)
    planned["open_value"] = planned["order_qty"] * planned["est_unit_price"]
    planned["category"] = "Planned"
    planned["cash_date"] = planned["need_date"]  # no terms info available
    return planned


@st.cache_data(show_spinner=False)
def _build(po_bytes, planned_bytes):
    open_pos = load_open_pos(po_bytes)
    planned_raw = load_planned_orders(planned_bytes)
    planned = estimate_planned_pricing(planned_raw, open_pos)
    return open_pos, planned


# ----------------------------------------------------------------------------
# SESSION-SHARED DATA ACCESS
# ----------------------------------------------------------------------------
def render_data_sidebar():
    """Renders the file uploader widgets and stores selections in session
    state so every page shares the same source files."""
    with st.sidebar:
        st.markdown("**Data Sources**")
        po_upload = st.file_uploader("Open Purchase Orders (.xlsx)", type=["xlsx"], key="po_upload")
        planned_upload = st.file_uploader("Planned Orders (.xlsx)", type=["xlsx"], key="planned_upload")
        st.caption("If no file is provided, the platform defaults to the source files in the working directory.")
        if po_upload is not None:
            st.session_state["po_source"] = po_upload
        if planned_upload is not None:
            st.session_state["planned_source"] = planned_upload


def get_data():
    """Returns (open_pos, planned) dataframes using whatever source is
    currently active in session state, falling back to default filenames."""
    po_source = st.session_state.get("po_source", PO_FILE_DEFAULT)
    planned_source = st.session_state.get("planned_source", PLANNED_FILE_DEFAULT)
    return _build(po_source, planned_source)


def apply_filters(df: pd.DataFrame, date_col: str, horizon_days: int,
                   suppliers=None, buyers=None, start: pd.Timestamp = None) -> pd.DataFrame:
    start = start or TODAY
    end = start + timedelta(days=horizon_days)
    out = df.copy()
    out = out[out[date_col].notna()]
    out = out[(out[date_col] >= start) & (out[date_col] <= end)]
    if suppliers:
        out = out[out["vendor"].isin(suppliers)]
    if buyers:
        out = out[out["buyer"].isin(buyers)]
    return out


def combined_spend(open_pos: pd.DataFrame, planned: pd.DataFrame, date_col: str,
                    horizon_days: int, suppliers=None, buyers=None,
                    include_planned=True) -> pd.DataFrame:
    f_committed = apply_filters(open_pos, date_col, horizon_days, suppliers, buyers)
    f_planned = (
        apply_filters(planned, date_col, horizon_days, suppliers, buyers)
        if include_planned else planned.iloc[0:0]
    )
    cols = ["buyer", "vendor", "part_id", date_col, "open_value", "category"]
    combined = pd.concat([f_committed[cols], f_planned[cols]], ignore_index=True)
    return combined, f_committed, f_planned


def confidence_label(pct: float) -> str:
    """Maps a 0-100 coverage percentage to an executive-friendly confidence label."""
    if pct >= 80:
        return "High"
    if pct >= 50:
        return "Moderate"
    if pct >= 20:
        return "Low"
    return "Very Low"
