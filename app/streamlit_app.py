# streamlit_app.py
# Stage 5 — Dashboard & Demo (SCMS DSS)
# Notes:
# - Run from project root:
#   streamlit run app/streamlit_app.py
# - This app expects Stage 4 output at:
#   data/processed/scms_dss_output.csv

from pathlib import Path

import pandas as pd
import streamlit as st


# -----------------------------------------------------------------------------
# Robust paths (independent from current working directory)
# -----------------------------------------------------------------------------
APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "scms_dss_output.csv"


# -----------------------------------------------------------------------------
# Page config
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="SCMS DSS Dashboard",
    page_icon="📦",
    layout="wide",
)

st.title("Shipment Disruption Risk Dashboard")

# -----------------------------------------------------------------------------
# Data loading
# -----------------------------------------------------------------------------
@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    """Load DSS output CSV."""
    return pd.read_csv(path)


# Show path debug info (useful for demo/troubleshooting)
with st.expander("Debug: Data path & file check", expanded=False):
    st.write("DATA_PATH:", str(DATA_PATH))
    st.write("File exists:", DATA_PATH.exists())

if not DATA_PATH.exists():
    st.error(f"File not found: {DATA_PATH}")
    st.info("Make sure you generated Stage 4 output: data/processed/scms_dss_output.csv")
    st.stop()

df = load_data(DATA_PATH)

# -----------------------------------------------------------------------------
# Basic validation (DSS output columns)
# -----------------------------------------------------------------------------
required_cols = ["risk_probability", "risk_level"]
missing = [c for c in required_cols if c not in df.columns]
if missing:
    st.error(f"Missing required columns in DSS output: {missing}")
    st.info("Stage 4 must export risk_probability and risk_level.")
    st.stop()

# Standardize types for safe filtering
df["risk_level"] = df["risk_level"].astype(str).str.lower().str.strip()

# Optional helpful columns (only if present)
if "recommended_priority" in df.columns:
    df["recommended_priority"] = df["recommended_priority"].astype(str).str.strip()

# -----------------------------------------------------------------------------
# Sidebar filters
# -----------------------------------------------------------------------------
st.sidebar.header("Filters")

# Helper to build multiselect with safe defaults
def multiselect_filter(label: str, col_name: str):
    if col_name not in df.columns:
        return None
    options = sorted(df[col_name].dropna().astype(str).unique().tolist())
    default = options  # default: show all
    return st.sidebar.multiselect(label, options, default=default)


country_sel = multiselect_filter("Country", "Country")
mode_sel = multiselect_filter("Shipment Mode", "Shipment Mode")
vendor_sel = multiselect_filter("Vendor", "Vendor")

risk_options = sorted(df["risk_level"].dropna().unique().tolist())
risk_sel = st.sidebar.multiselect("Risk level", risk_options, default=risk_options)

min_prob, max_prob = float(df["risk_probability"].min()), float(df["risk_probability"].max())
prob_range = st.sidebar.slider(
    "Risk probability range",
    min_value=0.0,
    max_value=1.0,
    value=(max(0.0, min_prob), min(1.0, max_prob)),
    step=0.01,
)

# Apply filters
df_f = df.copy()

if country_sel is not None and "Country" in df_f.columns:
    df_f = df_f[df_f["Country"].astype(str).isin(country_sel)]
if mode_sel is not None and "Shipment Mode" in df_f.columns:
    df_f = df_f[df_f["Shipment Mode"].astype(str).isin(mode_sel)]
if vendor_sel is not None and "Vendor" in df_f.columns:
    df_f = df_f[df_f["Vendor"].astype(str).isin(vendor_sel)]

df_f = df_f[df_f["risk_level"].isin([r.lower() for r in risk_sel])]
df_f = df_f[(df_f["risk_probability"] >= prob_range[0]) & (df_f["risk_probability"] <= prob_range[1])]

# -----------------------------------------------------------------------------
# KPI section
# -----------------------------------------------------------------------------
col1, col2, col3, col4 = st.columns(4)

total_shipments = len(df_f)
avg_risk = float(df_f["risk_probability"].mean()) if total_shipments else 0.0
high_risk_count = int((df_f["risk_level"] == "high").sum()) if total_shipments else 0
high_risk_share = (high_risk_count / total_shipments) if total_shipments else 0.0

col1.metric("Shipments (filtered)", f"{total_shipments}")
col2.metric("Avg risk probability", f"{avg_risk:.3f}")
col3.metric("High risk (count)", f"{high_risk_count}")
col4.metric("High risk (share)", f"{high_risk_share:.1%}")

st.divider()

# -----------------------------------------------------------------------------
# Charts (simple + safe)
# -----------------------------------------------------------------------------
left, right = st.columns([1, 1])

with left:
    st.subheader("Risk level distribution")
    risk_counts = df_f["risk_level"].value_counts().reindex(["low", "medium", "high"]).fillna(0)
    st.bar_chart(risk_counts)

with right:
    st.subheader("Top risk probabilities")
    top_n = min(15, len(df_f))
    if top_n == 0:
        st.info("No rows after filtering.")
    else:
        top_df = df_f.sort_values("risk_probability", ascending=False).head(top_n)
        # Use a minimal view for the bar chart
        chart_df = top_df[["risk_probability"]].reset_index(drop=True)
        st.line_chart(chart_df)

st.divider()

# -----------------------------------------------------------------------------
# Decision support table (action layer preview)
# -----------------------------------------------------------------------------
st.subheader("Decision table (action layer preview)")

# Choose columns to show (only those that exist)
preferred_cols = [
    "Country",
    "Shipment Mode",
    "Vendor",
    "risk_probability",
    "risk_level",
    "recommended_action",
    "recommended_priority",
    "delay_days",
    "delay_severity",
]
show_cols = [c for c in preferred_cols if c in df_f.columns]

# Always show at least these
for must in ["risk_probability", "risk_level"]:
    if must not in show_cols and must in df_f.columns:
        show_cols.append(must)

table_df = df_f.sort_values("risk_probability", ascending=False)[show_cols].reset_index(drop=True)

st.dataframe(table_df, use_container_width=True)

# Download filtered view
csv_bytes = table_df.to_csv(index=False).encode("utf-8")
st.download_button(
    label="Download filtered decision table (CSV)",
    data=csv_bytes,
    file_name="scms_dss_dashboard_filtered.csv",
    mime="text/csv",
)

st.divider()

# -----------------------------------------------------------------------------
# Demo guidance (simple scenario)
# -----------------------------------------------------------------------------
st.subheader("Demo script (quick)")
st.write(
    """
1) Use the sidebar filters to select a **country / mode / vendor**.
2) Focus on **High risk** and check the **top risk probabilities**.
3) Show the decision table and explain the recommended action/priority.
4) Download the filtered CSV as the “decision output” for stakeholders.
"""
)