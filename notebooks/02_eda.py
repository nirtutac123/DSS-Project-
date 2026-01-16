"""
Exploratory Data Analysis (EDA) – Decision-Oriented Analysis

The purpose of this stage is not only to explore the data,
but to understand why delivery disruptions occur
and to identify decision-relevant patterns
that can later support a Decision Support System (DSS).

This script performs:
    - Data profiling and validation
    - Disruption rate analysis
    - Delay distribution visualization
    - Country-level analysis
    - Shipment mode analysis
    - Vendor analysis
    - Cross-tabulation of severity by context variables

Note: This script creates visualizations but no output files.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path


def main():
    print("=" * 80)
    print("STAGE 2: Exploratory Data Analysis (EDA)")
    print("=" * 80)
    
    # Define paths
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    PROCESSED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "scms_subset_for_dss.csv"
    
    # Load the processed dataset
    print("\n[1/11] Loading processed dataset...")
    df = pd.read_csv(PROCESSED_DATA_PATH)
    print(f"Loaded dataset shape: {df.shape}")
    print(f"Columns: {len(df.columns)}")
    
    # Check for missing values
    print("\n[2/11] Checking for missing values...")
    missing_summary = df.isna().sum().sort_values(ascending=False).head(15)
    print("Missing values (top 15):")
    print(missing_summary)
    
    # Validate required columns
    print("\n[3/11] Validating required columns...")
    required_columns = ["delay_days", "disruption_flag", "delay_severity"]
    missing_required = [c for c in required_columns if c not in df.columns]
    
    if missing_required:
        print(f"ERROR: Missing required columns: {missing_required}")
        return
    
    print("OK - All required columns exist")
    print(df[required_columns].head())
    
    # Calculate disruption rate
    print("\n[4/11] Calculating disruption statistics...")
    disruption_rate = df["disruption_flag"].mean()
    print(f"Disruption rate (delayed shipments): {disruption_rate:.3f}")
    print("\nDelay days summary:")
    print(df["delay_days"].describe())
    
    # Visualize delay distribution
    print("\n[5/11] Plotting delay distribution...")
    plt.figure(figsize=(10, 6))
    plt.hist(df["delay_days"].dropna(), bins=30, edgecolor='black')
    plt.title("Distribution of Delay Days")
    plt.xlabel("Delay (days)")
    plt.ylabel("Count")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(PROJECT_ROOT / "data" / "processed" / "delay_distribution.png", dpi=100)
    print("Saved: delay_distribution.png")
    plt.close()
    
    # Delay severity distribution
    print("\n[6/11] Analyzing delay severity...")
    severity_counts = df["delay_severity"].value_counts(dropna=False)
    print(severity_counts)
    
    plt.figure(figsize=(10, 6))
    plt.bar(severity_counts.index.astype(str), severity_counts.values, edgecolor='black')
    plt.title("Delay Severity Distribution")
    plt.xlabel("Delay severity")
    plt.ylabel("Count")
    plt.xticks(rotation=30, ha="right")
    plt.grid(True, alpha=0.3, axis='y')
    plt.tight_layout()
    plt.savefig(PROJECT_ROOT / "data" / "processed" / "severity_distribution.png", dpi=100)
    print("Saved: severity_distribution.png")
    plt.close()
    
    # Country-level analysis
    print("\n[7/11] Analyzing disruption by country...")
    country_stats = (
        df.groupby("Country")
          .agg(
              shipments=("disruption_flag", "count"),
              disruption_rate=("disruption_flag", "mean"),
              avg_delay_days=("delay_days", "mean")
          )
          .sort_values("disruption_rate", ascending=False)
    )
    print(country_stats)
    
    plt.figure(figsize=(10, 6))
    plt.bar(country_stats.index.astype(str), country_stats["disruption_rate"].values, edgecolor='black')
    plt.title("Disruption Rate by Country")
    plt.xlabel("Country")
    plt.ylabel("Disruption rate")
    plt.xticks(rotation=30, ha="right")
    plt.grid(True, alpha=0.3, axis='y')
    plt.tight_layout()
    plt.savefig(PROJECT_ROOT / "data" / "processed" / "country_disruption.png", dpi=100)
    print("Saved: country_disruption.png")
    plt.close()
    
    # Shipment mode analysis
    print("\n[8/11] Analyzing disruption by shipment mode...")
    mode_stats = (
        df.groupby("Shipment Mode")
          .agg(
              shipments=("disruption_flag", "count"),
              disruption_rate=("disruption_flag", "mean"),
              avg_delay_days=("delay_days", "mean")
          )
          .sort_values("disruption_rate", ascending=False)
    )
    print(mode_stats)
    
    plt.figure(figsize=(10, 6))
    plt.bar(mode_stats.index.astype(str), mode_stats["disruption_rate"].values, edgecolor='black')
    plt.title("Disruption Rate by Shipment Mode")
    plt.xlabel("Shipment Mode")
    plt.ylabel("Disruption rate")
    plt.xticks(rotation=30, ha="right")
    plt.grid(True, alpha=0.3, axis='y')
    plt.tight_layout()
    plt.savefig(PROJECT_ROOT / "data" / "processed" / "mode_disruption.png", dpi=100)
    print("Saved: mode_disruption.png")
    plt.close()
    
    # Vendor analysis
    print("\n[9/11] Analyzing disruption by vendor...")
    vendor_stats = (
        df.groupby("Vendor")
          .agg(
              shipments=("disruption_flag", "count"),
              disruption_rate=("disruption_flag", "mean"),
              avg_delay_days=("delay_days", "mean")
          )
          .sort_values("disruption_rate", ascending=False)
    )
    print(vendor_stats)
    
    plt.figure(figsize=(12, 6))
    plt.bar(range(len(vendor_stats)), vendor_stats["disruption_rate"].values, edgecolor='black')
    plt.title("Disruption Rate by Vendor")
    plt.xlabel("Vendor")
    plt.ylabel("Disruption rate")
    plt.xticks(range(len(vendor_stats)), vendor_stats.index, rotation=45, ha="right")
    plt.grid(True, alpha=0.3, axis='y')
    plt.tight_layout()
    plt.savefig(PROJECT_ROOT / "data" / "processed" / "vendor_disruption.png", dpi=100)
    print("Saved: vendor_disruption.png")
    plt.close()
    
    # Cross-tabulation analysis
    print("\n[10/11] Cross-tabulation: Severity by Country...")
    severity_by_country = (
        pd.crosstab(df["Country"], df["delay_severity"], normalize="index")
    )
    print(severity_by_country)
    
    print("\n[10/11] Cross-tabulation: Severity by Shipment Mode...")
    severity_by_mode = (
        pd.crosstab(df["Shipment Mode"], df["delay_severity"], normalize="index")
    )
    print(severity_by_mode)
    
    # Draft insights
    print("\n[11/11] Draft DSS Insights (auto-generated):")
    top_country = country_stats.index[0]
    top_vendor = vendor_stats.index[0]
    top_mode = mode_stats.index[0]
    
    print(f"- Highest disruption rate country: {top_country}")
    print(f"- Highest disruption rate vendor: {top_vendor}")
    print(f"- Highest disruption rate shipment mode: {top_mode}")
    print("- Next step: interpret these patterns and convert them into decision rules in Stage 4.")
    
    print("\n" + "=" * 80)
    print("STAGE 2: COMPLETED!")
    print("Visualizations saved in: data/processed/")
    print("=" * 80)


if __name__ == "__main__":
    main()
