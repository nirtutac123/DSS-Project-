from __future__ import annotations

from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd
import yaml
import matplotlib.pyplot as plt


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
    if col in df.columns:
        df[col] = pd.to_datetime(df[col], errors="coerce")


def save_fig(path: Path) -> None:
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close()


def main() -> None:
    project_root = Path(__file__).resolve().parents[2]
    paths_cfg = load_paths(project_root / "config" / "paths.yaml")

    processed_dir = project_root / paths_cfg["data"]["processed"]
    figures_dir = project_root / paths_cfg["reports"]["figures"]
    eval_dir = project_root / paths_cfg["reports"]["evaluation"]

    ensure_dir(figures_dir)
    ensure_dir(eval_dir)

    input_path = processed_dir / "scms_features.csv"
    if not input_path.exists():
        raise FileNotFoundError(
            f"Missing Phase 4 output: {input_path}\n"
            "Expected file name: scms_features.csv"
        )

    df = pd.read_csv(input_path)

    # Required columns
    required = ["delay_days", "late_flag", "Line Item Value", "Shipment Mode", "Country"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise KeyError(f"Missing required columns for sanity checks: {missing}")

    # Ensure numeric types where needed
    df["delay_days"] = pd.to_numeric(df["delay_days"], errors="coerce")
    df["late_flag"] = pd.to_numeric(df["late_flag"], errors="coerce")
    df["Line Item Value"] = pd.to_numeric(df["Line Item Value"], errors="coerce")

    # Optional datetime checks
    for c in ["Scheduled Delivery Date", "Delivered to Client Date", "Delivery Recorded Date"]:
        safe_to_datetime(df, c)

    # -----------------------------
    # A) Core sanity stats
    # -----------------------------
    n_rows = len(df)
    delay_nonnull = int(df["delay_days"].notna().sum())
    late_nonnull = int(df["late_flag"].notna().sum())
    late_rate = float(df.loc[df["late_flag"].notna(), "late_flag"].mean()) if late_nonnull else np.nan

    # Outlier-style checks (not removing, just reporting)
    neg_extreme = int((df["delay_days"] < -60).sum())
    pos_extreme = int((df["delay_days"] > 60).sum())

    # Basic distribution stats
    delay_desc = df["delay_days"].describe(percentiles=[0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99])

    # -----------------------------
    # B) Figure 1: Delay distribution
    # -----------------------------
    # Focus on a reasonable window for the histogram (still report extremes in txt)
    delay_clip = df["delay_days"].clip(lower=-60, upper=60)

    plt.figure()
    plt.hist(delay_clip.dropna(), bins=50)
    plt.title("Delay Distribution (clipped to [-60, 60] days)")
    plt.xlabel("delay_days")
    plt.ylabel("count")
    save_fig(figures_dir / "fig_delay_distribution.png")

    # -----------------------------
    # C) Figure 2: Late rate by shipment mode
    # -----------------------------
    grp_ship = (
        df.dropna(subset=["Shipment Mode", "late_flag"])
          .groupby("Shipment Mode")["late_flag"]
          .mean()
          .sort_values(ascending=False)
    )

    plt.figure()
    plt.bar(grp_ship.index.astype(str), grp_ship.values)
    plt.title("Late Rate by Shipment Mode")
    plt.xlabel("Shipment Mode")
    plt.ylabel("late_rate")
    plt.xticks(rotation=30, ha="right")
    save_fig(figures_dir / "fig_late_rate_by_shipment_mode.png")

    # -----------------------------
    # D) Figure 3: Late rate top countries (by volume)
    # -----------------------------
    country_counts = df["Country"].value_counts(dropna=False)
    top_countries = country_counts.index[:10]

    grp_country = (
        df[df["Country"].isin(top_countries)]
          .dropna(subset=["late_flag"])
          .groupby("Country")["late_flag"]
          .mean()
          .reindex(top_countries)
    )

    plt.figure()
    plt.bar(grp_country.index.astype(str), grp_country.values)
    plt.title("Late Rate (Top 10 Countries by Volume)")
    plt.xlabel("Country")
    plt.ylabel("late_rate")
    plt.xticks(rotation=30, ha="right")
    save_fig(figures_dir / "fig_late_rate_top_countries.png")

    # -----------------------------
    # E) Figure 4: Delay vs Line Item Value (log-scaled x)
    # -----------------------------
    # Use log1p for stability; keep original raw values unchanged
    sub = df[["delay_days", "Line Item Value"]].dropna()
    x = np.log1p(sub["Line Item Value"].values)
    y = sub["delay_days"].values

    # Downsample if very dense (keeps plot readable)
    if len(sub) > 3000:
        idx = np.random.RandomState(42).choice(len(sub), size=3000, replace=False)
        x = x[idx]
        y = y[idx]

    plt.figure()
    plt.scatter(x, y, s=8)
    plt.title("Delay vs Line Item Value (log1p scale)")
    plt.xlabel("log1p(Line Item Value)")
    plt.ylabel("delay_days")
    save_fig(figures_dir / "fig_delay_vs_value.png")

    # -----------------------------
    # F) Write summary report
    # -----------------------------
    summary_lines = []
    summary_lines.append("SANITY CHECKS SUMMARY")
    summary_lines.append("-" * 80)
    summary_lines.append(f"Generated: {datetime.now().isoformat(timespec='seconds')}")
    summary_lines.append(f"Input file: {input_path.as_posix()}")
    summary_lines.append("")
    summary_lines.append("1) BASIC COUNTS")
    summary_lines.append("-" * 80)
    summary_lines.append(f"Rows: {n_rows}")
    summary_lines.append(f"delay_days non-null: {delay_nonnull}")
    summary_lines.append(f"late_flag non-null:  {late_nonnull}")
    summary_lines.append(f"Late rate (late_flag mean): {late_rate:.4f}")
    summary_lines.append("")
    summary_lines.append("2) DELAY DISTRIBUTION (days)")
    summary_lines.append("-" * 80)
    for k, v in delay_desc.to_dict().items():
        # describe keys include count/mean/std/min/1%/5%/25%/50%/75%/95%/99%/max
        if pd.isna(v):
            summary_lines.append(f"{k:>6}: NaN")
        else:
            summary_lines.append(f"{k:>6}: {float(v):.4f}")
    summary_lines.append("")
    summary_lines.append("3) EXTREME VALUES (NOT REMOVED)")
    summary_lines.append("-" * 80)
    summary_lines.append(f"delay_days < -60: {neg_extreme}")
    summary_lines.append(f"delay_days >  60: {pos_extreme}")
    summary_lines.append("")
    summary_lines.append("4) FIGURES GENERATED")
    summary_lines.append("-" * 80)
    summary_lines.append("reports/figures/fig_delay_distribution.png")
    summary_lines.append("reports/figures/fig_late_rate_by_shipment_mode.png")
    summary_lines.append("reports/figures/fig_late_rate_top_countries.png")
    summary_lines.append("reports/figures/fig_delay_vs_value.png")
    summary_lines.append("")
    summary_lines.append("NOTES")
    summary_lines.append("-" * 80)
    summary_lines.append("- No rows were dropped.")
    summary_lines.append("- No missing values were imputed.")
    summary_lines.append("- Extremes are reported for transparency; handling decisions come later if needed.")

    (eval_dir / "sanity_checks_summary.txt").write_text("\n".join(summary_lines), encoding="utf-8")


if __name__ == "__main__":
    main()