from __future__ import annotations

from pathlib import Path
from datetime import datetime

import pandas as pd
import yaml


def load_paths(config_path: Path) -> dict:
    if not config_path.exists():
        raise FileNotFoundError(f"Missing config file: {config_path}")

    with config_path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    # Basic validation
    required = ["data", "reports", "models"]
    for k in required:
        if k not in cfg:
            raise KeyError(f"paths.yaml is missing required key: '{k}'")

    return cfg


def ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def build_delay_bucket(delay_days: pd.Series) -> pd.Series:
    """
    Simple buckets that are easy to explain to the professor and for dashboard filters.
    """
    # Use pandas cut with explicit labels
    bins = [-10**9, -1, 0, 3, 7, 14, 10**9]
    labels = ["early", "on_time", "late_1_3", "late_4_7", "late_8_14", "late_15_plus"]

    # If delay_days is NaN, bucket will stay NaN
    return pd.cut(delay_days, bins=bins, labels=labels)


def main() -> None:
    project_root = Path(__file__).resolve().parents[2]  # .../dss-scms-disruption
    paths_cfg = load_paths(project_root / "config" / "paths.yaml")

    # Paths from config
    interim_dir = project_root / paths_cfg["data"]["interim"]
    processed_dir = project_root / paths_cfg["data"]["processed"]

    reports_cleaning_dir = project_root / paths_cfg["reports"]["cleaning"]

    ensure_dir(processed_dir)
    ensure_dir(reports_cleaning_dir)

    input_path = interim_dir / "scms_clean.csv"
    if not input_path.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found: {input_path}\n"
            "Expected file name: scms_clean.csv (from Phase 2)"
        )

    df = pd.read_csv(input_path)

    # Required columns for delay logic
    col_sched = "Scheduled Delivery Date"
    col_deliv = "Delivered to Client Date"

    missing_cols = [c for c in [col_sched, col_deliv] if c not in df.columns]
    if missing_cols:
        raise KeyError(f"Missing required date columns: {missing_cols}")

    # Safety: make sure they are datetime (cleaning phase should already do this, but we enforce it)
    df[col_sched] = pd.to_datetime(df[col_sched], errors="coerce")
    df[col_deliv] = pd.to_datetime(df[col_deliv], errors="coerce")

    # delay_days (int-like, but keep as float if NaNs exist)
    df["delay_days"] = (df[col_deliv] - df[col_sched]).dt.days

    # late_flag: late if delay_days > 0
    # If delay_days is NaN, late_flag will be NaN (we do not impute here)
    df["late_flag"] = df["delay_days"].apply(lambda x: 1 if pd.notna(x) and x > 0 else (0 if pd.notna(x) else pd.NA))

    # Optional helper bucket (useful for reporting/dashboard)
    df["delay_bucket"] = build_delay_bucket(df["delay_days"])

    # Save output
    out_csv = processed_dir / "scms_with_target.csv"
    df.to_csv(out_csv, index=False)

    # Build summary report
    total_rows = len(df)
    delay_nonnull = df["delay_days"].notna().sum()
    delay_null = total_rows - delay_nonnull

    if delay_nonnull > 0:
        delay_min = int(df["delay_days"].min())
        delay_max = int(df["delay_days"].max())
        delay_mean = float(df["delay_days"].mean())
        delay_median = float(df["delay_days"].median())
    else:
        delay_min = delay_max = None
        delay_mean = delay_median = None

    late_nonnull = df["late_flag"].dropna()
    late_rate = float(late_nonnull.mean()) if len(late_nonnull) > 0 else None

    bucket_counts = df["delay_bucket"].value_counts(dropna=False)

    report_lines = []
    report_lines.append("TARGET & DELAY DEFINITION SUMMARY")
    report_lines.append("-" * 80)
    report_lines.append(f"Generated: {datetime.now().isoformat(timespec='seconds')}")
    report_lines.append(f"Input file:  {input_path.as_posix()}")
    report_lines.append(f"Output file: {out_csv.as_posix()}")
    report_lines.append("")
    report_lines.append("1) TARGET VARIABLES CREATED")
    report_lines.append("-" * 80)
    report_lines.append("delay_days  = Delivered to Client Date - Scheduled Delivery Date (days)")
    report_lines.append("late_flag   = 1 if delay_days > 0 else 0 (NaN preserved)")
    report_lines.append("delay_bucket= early / on_time / late_1_3 / late_4_7 / late_8_14 / late_15_plus")
    report_lines.append("")
    report_lines.append("2) BASIC STATS")
    report_lines.append("-" * 80)
    report_lines.append(f"Rows: {total_rows}")
    report_lines.append(f"delay_days non-null: {delay_nonnull}")
    report_lines.append(f"delay_days missing:  {delay_null}")
    if delay_min is not None:
        report_lines.append(f"delay_days min: {delay_min}")
        report_lines.append(f"delay_days max: {delay_max}")
        report_lines.append(f"delay_days mean: {delay_mean:.3f}")
        report_lines.append(f"delay_days median: {delay_median:.3f}")
    else:
        report_lines.append("delay_days stats: not available (all missing)")
    if late_rate is not None:
        report_lines.append(f"late_flag rate (delay_days > 0): {late_rate:.4f}")
    else:
        report_lines.append("late_flag rate: not available")
    report_lines.append("")
    report_lines.append("3) DELAY BUCKET COUNTS")
    report_lines.append("-" * 80)
    for k, v in bucket_counts.items():
        report_lines.append(f"{str(k):>12} : {int(v)}")
    report_lines.append("")
    report_lines.append("NOTES")
    report_lines.append("-" * 80)
    report_lines.append("- No rows were dropped.")
    report_lines.append("- No missing values were imputed.")
    report_lines.append("- If delay_days is missing, late_flag is kept as NaN.")
    report_lines.append("- Negative delay_days means early delivery (not a disruption).")

    report_path = reports_cleaning_dir / "target_definition_summary.txt"
    report_path.write_text("\n".join(report_lines), encoding="utf-8")


if __name__ == "__main__":
    main()