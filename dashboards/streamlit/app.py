from __future__ import annotations

from pathlib import Path
import pandas as pd
import streamlit as st


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


@st.cache_data
def load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


def safe_int(x, default=0):
    try:
        return int(x)
    except Exception:
        return default


def safe_float(x, default=0.0):
    try:
        return float(x)
    except Exception:
        return default


# ----------------------------
# App
# ----------------------------
st.set_page_config(page_title="SCMS Risk Dashboard", layout="wide")

root = project_root()
marts_dir = root / "data" / "marts"

required_files = {
    "country": marts_dir / "mart_country_risk.csv",
    "mode": marts_dir / "mart_shipment_mode_risk.csv",
    "time": marts_dir / "mart_time_risk.csv",
}

missing = [k for k, p in required_files.items() if not p.exists()]
if missing:
    st.error(
        "Missing marts files. Please run Phase 7 again and ensure these exist:\n\n"
        "- data/marts/mart_country_risk.csv\n"
        "- data/marts/mart_shipment_mode_risk.csv\n"
        "- data/marts/mart_time_risk.csv\n"
    )
    st.stop()

df_country = load_csv(required_files["country"])
df_mode = load_csv(required_files["mode"])
df_time = load_csv(required_files["time"])

# Basic column checks (fail fast if schema changes)
for name, df, cols in [
    ("mart_country_risk.csv", df_country, ["Country", "shipments", "avg_risk", "high_risk_share"]),
    ("mart_shipment_mode_risk.csv", df_mode, ["Shipment Mode", "shipments", "avg_risk", "high_risk_share"]),
    ("mart_time_risk.csv", df_time, ["scheduled_year", "scheduled_month", "shipments", "avg_risk", "high_risk_share"]),
]:
    missing_cols = [c for c in cols if c not in df.columns]
    if missing_cols:
        st.error(f"Schema issue in {name}. Missing columns: {missing_cols}")
        st.stop()

# Build a time index for plotting
df_time = df_time.copy()
df_time["scheduled_year"] = pd.to_numeric(df_time["scheduled_year"], errors="coerce")
df_time["scheduled_month"] = pd.to_numeric(df_time["scheduled_month"], errors="coerce")
df_time = df_time.dropna(subset=["scheduled_year", "scheduled_month"])
df_time["year_month"] = (
    df_time["scheduled_year"].astype(int).astype(str)
    + "-"
    + df_time["scheduled_month"].astype(int).astype(str).str.zfill(2)
)
df_time = df_time.sort_values(["scheduled_year", "scheduled_month"])

# ----------------------------
# Sidebar filters
# ----------------------------
st.sidebar.title("Filters")

years = sorted(df_time["scheduled_year"].dropna().astype(int).unique().tolist())
if not years:
    st.sidebar.warning("No valid year values found in mart_time_risk.csv.")
    year_selected = None
else:
    year_selected = st.sidebar.selectbox("Year", options=["All"] + years, index=0)

if year_selected != "All" and year_selected is not None:
    df_time_f = df_time[df_time["scheduled_year"].astype(int) == int(year_selected)].copy()
else:
    df_time_f = df_time.copy()

# Top N controls for readability
top_n_countries = st.sidebar.slider("Top countries shown", min_value=5, max_value=20, value=10, step=1)
top_n_modes = st.sidebar.slider("Shipment modes shown", min_value=2, max_value=10, value=4, step=1)

st.sidebar.caption("Data source: data/marts/*.csv (Phase 7 outputs)")

# ----------------------------
# Title
# ----------------------------
st.title("SCMS Supply Chain Risk Dashboard")
st.caption("Decision Support System view: risk score and high-risk share from the trained baseline model.")

# ----------------------------
# KPI Row
# ----------------------------
total_shipments = safe_int(df_time_f["shipments"].sum(), 0)

# weighted avg risk (weights = shipments) for a better KPI
if total_shipments > 0:
    weighted_avg_risk = (df_time_f["avg_risk"] * df_time_f["shipments"]).sum() / total_shipments
    weighted_high_risk = (df_time_f["high_risk_share"] * df_time_f["shipments"]).sum() / total_shipments
else:
    weighted_avg_risk = 0.0
    weighted_high_risk = 0.0

k1, k2, k3 = st.columns(3)
k1.metric("Total Shipments", f"{total_shipments:,}")
k2.metric("Average Risk (weighted)", f"{weighted_avg_risk:.3f}")
k3.metric("High-Risk Share (weighted)", f"{weighted_high_risk:.1%}")

st.divider()

# ----------------------------
# Row 1: Trend
# ----------------------------
left, right = st.columns([2, 1])

with left:
    st.subheader("Risk Trend Over Time")
    trend_df = df_time_f[["year_month", "avg_risk", "high_risk_share", "shipments"]].copy()
    trend_df = trend_df.set_index("year_month")
    st.line_chart(trend_df[["avg_risk", "high_risk_share"]])

with right:
    st.subheader("Monthly Summary (Top 12)")
    top_months = (
        df_time_f.sort_values("avg_risk", ascending=False)
        .head(12)[["year_month", "shipments", "avg_risk", "high_risk_share"]]
    )
    st.dataframe(top_months, use_container_width=True, hide_index=True)

st.divider()

# ----------------------------
# Row 2: Drivers (mode) and hotspots (country)
# ----------------------------
c1, c2 = st.columns(2)

with c1:
    st.subheader("Risk by Shipment Mode")
    mode_df = df_mode.copy()
    mode_df["shipments"] = pd.to_numeric(mode_df["shipments"], errors="coerce")
    mode_df["avg_risk"] = pd.to_numeric(mode_df["avg_risk"], errors="coerce")
    mode_df = mode_df.dropna(subset=["Shipment Mode", "avg_risk", "shipments"])
    mode_df = mode_df.sort_values("avg_risk", ascending=False).head(top_n_modes)

    st.bar_chart(mode_df.set_index("Shipment Mode")[["avg_risk"]])

    st.caption("Tip: higher avg_risk suggests higher expected delay probability for that shipment mode.")
    st.dataframe(
        mode_df[["Shipment Mode", "shipments", "avg_risk", "high_risk_share"]],
        use_container_width=True,
        hide_index=True,
    )

with c2:
    st.subheader("Risk Hotspots by Country")
    country_df = df_country.copy()
    country_df["shipments"] = pd.to_numeric(country_df["shipments"], errors="coerce")
    country_df["avg_risk"] = pd.to_numeric(country_df["avg_risk"], errors="coerce")
    country_df = country_df.dropna(subset=["Country", "avg_risk", "shipments"])

    # Filter to top N by volume, then sort by risk
    top_by_volume = country_df.sort_values("shipments", ascending=False).head(max(top_n_countries, 10))
    top_by_risk = top_by_volume.sort_values("avg_risk", ascending=False).head(top_n_countries)

    st.bar_chart(top_by_risk.set_index("Country")[["avg_risk"]])

    st.caption("Countries shown are selected from the highest-volume group to avoid tiny-sample noise.")
    st.dataframe(
        top_by_risk[["Country", "shipments", "avg_risk", "high_risk_share"]],
        use_container_width=True,
        hide_index=True,
    )

st.divider()

# ----------------------------
# Download section
# ----------------------------
st.subheader("Export (for report / presentation)")

exp1, exp2, exp3 = st.columns(3)

with exp1:
    st.download_button(
        "Download mart_country_risk.csv",
        data=(marts_dir / "mart_country_risk.csv").read_bytes(),
        file_name="mart_country_risk.csv",
        mime="text/csv",
    )
with exp2:
    st.download_button(
        "Download mart_shipment_mode_risk.csv",
        data=(marts_dir / "mart_shipment_mode_risk.csv").read_bytes(),
        file_name="mart_shipment_mode_risk.csv",
        mime="text/csv",
    )
with exp3:
    st.download_button(
        "Download mart_time_risk.csv",
        data=(marts_dir / "mart_time_risk.csv").read_bytes(),
        file_name="mart_time_risk.csv",
        mime="text/csv",
    )

st.caption("Dashboard uses only marts outputs. No pipeline changes are required to switch visualization tools.")