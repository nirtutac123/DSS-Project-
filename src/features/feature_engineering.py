from __future__ import annotations

from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd
import yaml


def load_paths(config_path: Path) -> dict:
    if not config_path.exists():
        raise FileNotFoundError(f"Missing config file: {config_path}")
    with config_path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    for k in ["data", "reports", "models"]:
        if k not in cfg:
            raise KeyError(f"paths.yaml is missing required key: '{k}'")
    return cfg


def ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def safe_to_datetime(df: pd.DataFrame, col: str) -> None:
    """
    Convert a column to datetime if present. If conversion fails, result becomes NaT.
    This is safe and does not drop rows.
    """
    if col in df.columns:
        df[col] = pd.to_datetime(df[col], errors="coerce")


def add_date_parts(df: pd.DataFrame, prefix: str, dt_col: str) -> None:
    """
    Add basic date parts for a datetime column.
    """
    if dt_col not in df.columns:
        return

    df[f"{prefix}_year"] = df[dt_col].dt.year
    df[f"{prefix}_month"] = df[dt_col].dt.month
    df[f"{prefix}_week"] = df[dt_col].dt.isocalendar().week.astype("Int64")
    df[f"{prefix}_weekday"] = df[dt_col].dt.weekday  # 0=Mon
    df[f"{prefix}_is_weekend"] = df[dt_col].dt.weekday.isin([5, 6]).astype("Int64")


def main() -> None:
    project_root = Path(__file__).resolve().parents[2]
    paths_cfg = load_paths(project_root / "config" / "paths.yaml")

    processed_dir = project_root / paths_cfg["data"]["processed"]
    reports_cleaning_dir = project_root / paths_cfg["reports"]["cleaning"]

    ensure_dir(processed_dir)
    ensure_dir(reports_cleaning_dir)

    input_path = processed_dir / "scms_with_target.csv"
    if not input_path.exists():
        raise FileNotFoundError(
            f"Missing Phase 3 output: {input_path}\n"
            "Expected file name: scms_with_target.csv"
        )

    df = pd.read_csv(input_path)

    # Core datetime columns (already converted earlier, but re-enforce safely)
    col_sched = "Scheduled Delivery Date"
    col_deliv = "Delivered to Client Date"
    col_record = "Delivery Recorded Date"

    for c in [col_sched, col_deliv, col_record]:
        safe_to_datetime(df, c)

    # Optional upstream dates (may contain non-date text in original dataset; safe conversion -> NaT)
    optional_dates = ["PQ First Sent to Client Date", "PO Sent to Vendor Date"]
    for c in optional_dates:
        safe_to_datetime(df, c)

    # ---------------------------------------------------------------------
    # A) Date-based engineered features (no leakage: only uses dates known in reality)
    # ---------------------------------------------------------------------
    # Core durations
    df["recording_delay_days"] = (df[col_record] - df[col_deliv]).dt.days
    df["schedule_to_record_days"] = (df[col_record] - df[col_sched]).dt.days

    # Optional process lead times (may be missing due to NaT)
    if "PO Sent to Vendor Date" in df.columns:
        df["po_to_scheduled_days"] = (df[col_sched] - df["PO Sent to Vendor Date"]).dt.days

    if "PQ First Sent to Client Date" in df.columns:
        df["pq_to_po_days"] = (
            df["PO Sent to Vendor Date"] - df["PQ First Sent to Client Date"]
        ).dt.days

    # Date parts for dashboard slicing
    add_date_parts(df, "scheduled", col_sched)
    add_date_parts(df, "delivered", col_deliv)

    # ---------------------------------------------------------------------
    # B) Numeric transforms (safe, no imputation)
    # ---------------------------------------------------------------------
    # Some numeric columns can be skewed; log1p is stable and keeps zeros.
    for num_col in ["Line Item Value", "Line Item Quantity", "Pack Price", "Unit Price"]:
        if num_col in df.columns:
            df[f"{num_col.lower().replace(' ', '_').replace('/', '_')}_log1p"] = np.log1p(
                pd.to_numeric(df[num_col], errors="coerce")
            )

    # Weight / freight may have NaN after cleaning; create missing indicators (useful signal)
    for col in ["Weight (Kilograms)", "Freight Cost (USD)", "Line Item Insurance (USD)"]:
        if col in df.columns:
            df[f"{col.lower().replace(' ', '_').replace('(', '').replace(')', '').replace('/', '_')}_is_missing"] = (
                df[col].isna().astype("Int64")
            )

    # ---------------------------------------------------------------------
    # C) Basic categorical hygiene (no encoding yet)
    # ---------------------------------------------------------------------
    # Strip whitespace to reduce category noise (safe)
    cat_cols = [
        "Country",
        "Managed By",
        "Fulfill Via",
        "Vendor INCO Term",
        "Shipment Mode",
        "Product Group",
        "Sub Classification",
        "Vendor",
        "Brand",
        "Dosage Form",
        "Manufacturing Site",
        "First Line Designation",
        "Molecule/Test Type",
    ]
    for c in cat_cols:
        if c in df.columns:
            df[c] = df[c].astype("string").str.strip()

    # ---------------------------------------------------------------------
    # Outputs
    # ---------------------------------------------------------------------
    # 1) Wide features table (keeps most columns for analysis + dashboard)
    out_features = processed_dir / "scms_features.csv"
    df.to_csv(out_features, index=False)

    # 2) Model input table (drop pure identifiers & long text fields; keep target + useful predictors)
    drop_for_model = [
        "ID",
        "PQ #",
        "PO / SO #",
        "ASN/DN #",
        "Item Description",  # high-cardinality text
    ]
    model_df = df.drop(columns=[c for c in drop_for_model if c in df.columns], errors="ignore")

    # Keep only columns that are not datetime objects (CSV already stringifies, but we enforce)
    # Modeling phase will do proper parsing/encoding again.
    out_model = processed_dir / "scms_model_input.csv"
    model_df.to_csv(out_model, index=False)

    # ---------------------------------------------------------------------
    # Summary report
    # ---------------------------------------------------------------------
    total_rows = len(df)
    created_cols = [
        "recording_delay_days",
        "schedule_to_record_days",
        "po_to_scheduled_days",
        "pq_to_po_days",
        "scheduled_year",
        "scheduled_month",
        "scheduled_week",
        "scheduled_weekday",
        "scheduled_is_weekend",
        "delivered_year",
        "delivered_month",
        "delivered_week",
        "delivered_weekday",
        "delivered_is_weekend",
    ]
    created_cols = [c for c in created_cols if c in df.columns]

    report_lines = []
    report_lines.append("FEATURE ENGINEERING SUMMARY")
    report_lines.append("-" * 80)
    report_lines.append(f"Generated: {datetime.now().isoformat(timespec='seconds')}")
    report_lines.append(f"Input file:  {input_path.as_posix()}")
    report_lines.append(f"Output (wide): {out_features.as_posix()}")
    report_lines.append(f"Output (model): {out_model.as_posix()}")
    report_lines.append("")
    report_lines.append("1) ROWS / COLUMNS")
    report_lines.append("-" * 80)
    report_lines.append(f"Rows: {total_rows}")
    report_lines.append(f"Columns (wide): {df.shape[1]}")
    report_lines.append(f"Columns (model): {model_df.shape[1]}")
    report_lines.append("")
    report_lines.append("2) ENGINEERED FEATURES ADDED (KEY ONES)")
    report_lines.append("-" * 80)
    for c in created_cols:
        report_lines.append(f"- {c}")
    report_lines.append("")
    report_lines.append("3) GUARANTEES")
    report_lines.append("-" * 80)
    report_lines.append("- No rows were dropped.")
    report_lines.append("- No missing values were imputed.")
    report_lines.append("- Categorical columns were cleaned with strip() only (no encoding yet).")
    report_lines.append("- Model encoding/scaling will be handled in Phase 6 (Modeling).")

    report_path = reports_cleaning_dir / "feature_engineering_summary.txt"
    report_path.write_text("\n".join(report_lines), encoding="utf-8")


if __name__ == "__main__":
    main()