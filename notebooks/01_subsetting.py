"""
Data Engineering & Preprocessing – Subsetting Stage

This script represents the first step of the DSS project.

Objective:
    The goal of this step is to create a scoped, clean, and analytics-ready dataset
    from the original SCMS delivery history data.
    All subsequent analysis, modeling, and decision-support components of the project
    are built exclusively on the output of this script.

Key Operations Performed:
    - Load the original (raw) dataset without modifying it
    - Perform robust date parsing for critical delivery-related fields
    - Remove records with missing critical dates required for delay calculation
    - Create delay-based variables:
        * delay_days
        * disruption_flag
        * delay_severity
    - Apply intentional subsetting to define a clear decision scope:
        * Time window: 2 years
        * Countries: top 3 countries by shipment volume
        * Shipment modes: top 2 most frequent modes
        * Vendors: top 5 vendors within the scoped data
    - Apply minimal handling of non-critical missing values
    - Export the resulting dataset as a processed CSV file

Design Principles:
    - The raw dataset is preserved unchanged for transparency
    - Subsetting is performed programmatically to ensure reproducibility
    - The scope is intentionally constrained to support interpretability
      and realistic decision-making at a master's level

Output:
    data/processed/scms_subset_for_dss.csv
"""

# Core libraries
import pandas as pd
from pathlib import Path


def main():
    print("=" * 80)
    print("STAGE 1: Data Subsetting and Preprocessing")
    print("=" * 80)
    
    # Define project root and data paths
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    
    RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "SCMS_Delivery_History_Dataset.csv"
    PROCESSED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "scms_subset_for_dss.csv"
    
    # Ensure processed directory exists
    PROCESSED_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    # Load raw dataset (do NOT modify raw data)
    print("\n[1/8] Loading raw dataset...")
    df = pd.read_csv(RAW_DATA_PATH)
    print(f"Raw dataset shape: {df.shape}")
    
    # List of date-related columns to parse
    print("\n[2/8] Parsing date columns...")
    date_columns = [
        "PQ First Sent to Client Date",
        "PO Sent to Vendor Date",
        "Scheduled Delivery Date",
        "Delivered to Client Date",
        "Delivery Recorded Date",
    ]
    
    # Convert date columns to datetime (invalid values become NaT)
    for col in date_columns:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce", dayfirst=True)
    
    # Drop records missing critical dates required for delay calculation
    print("\n[3/8] Removing records with missing critical dates...")
    df = df.dropna(subset=[
        "Scheduled Delivery Date",
        "Delivered to Client Date"
    ])
    print(f"Dataset shape after dropping missing critical dates: {df.shape}")
    
    # Calculate delivery delay in days
    print("\n[4/8] Creating delay-based variables...")
    df["delay_days"] = (
        df["Delivered to Client Date"] - df["Scheduled Delivery Date"]
    ).dt.days
    
    # Binary disruption flag: 1 = delayed, 0 = on-time or early
    df["disruption_flag"] = (df["delay_days"] > 0).astype(int)
    
    # Optional: delay severity categories for DSS rules
    df["delay_severity"] = pd.cut(
        df["delay_days"],
        bins=[-10_000, 0, 6, 10_000],
        labels=["on_time_or_early", "minor_delay_1_6", "major_delay_7_plus"]
    )
    
    print("Sample of delay variables:")
    print(df[["delay_days", "disruption_flag", "delay_severity"]].head())
    
    # Subsetting criteria (initial working scope)
    print("\n[5/8] Applying subsetting criteria...")
    TIME_WINDOW_YEARS = 2
    TOP_N_COUNTRIES = 3
    TOP_N_SHIPMENT_MODES = 2
    TOP_N_VENDORS = 5
    
    # Determine time window based on scheduled delivery date
    min_year = df["Scheduled Delivery Date"].dt.year.min()
    start_year = min_year
    end_year = start_year + TIME_WINDOW_YEARS - 1
    
    df_sub = df[
        (df["Scheduled Delivery Date"].dt.year >= start_year) &
        (df["Scheduled Delivery Date"].dt.year <= end_year)
    ].copy()
    
    print(f"Time window selected: {start_year}–{end_year}")
    print(f"Shape after time filtering: {df_sub.shape}")
    
    # Select top countries by shipment volume
    top_countries = (
        df_sub["Country"]
        .value_counts()
        .head(TOP_N_COUNTRIES)
        .index
    )
    
    df_sub = df_sub[df_sub["Country"].isin(top_countries)].copy()
    
    print(f"Selected countries: {list(top_countries)}")
    print(f"Shape after country filtering: {df_sub.shape}")
    
    # Select top shipment modes
    top_modes = (
        df_sub["Shipment Mode"]
        .value_counts()
        .head(TOP_N_SHIPMENT_MODES)
        .index
    )
    
    df_sub = df_sub[df_sub["Shipment Mode"].isin(top_modes)].copy()
    
    print(f"Selected shipment modes: {list(top_modes)}")
    print(f"Shape after shipment mode filtering: {df_sub.shape}")
    
    # Select top vendors within the scoped data
    top_vendors = (
        df_sub["Vendor"]
        .value_counts()
        .head(TOP_N_VENDORS)
        .index
    )
    
    df_sub = df_sub[df_sub["Vendor"].isin(top_vendors)].copy()
    
    print(f"Selected vendors: {list(top_vendors)}")
    print(f"Shape after vendor filtering: {df_sub.shape}")
    
    # Minimal handling of non-critical missing values
    print("\n[6/8] Handling missing values in non-critical columns...")
    
    # Numeric columns (only if used later)
    numeric_columns = [
        "Weight (Kilograms)",
        "Freight Cost (USD)",
        "Line Item Insurance (USD)"
    ]
    
    for col in numeric_columns:
        if col in df_sub.columns:
            df_sub[col] = pd.to_numeric(df_sub[col], errors="coerce")
            df_sub[col] = df_sub[col].fillna(df_sub[col].median())
    
    # Categorical columns
    categorical_columns = [
        "Shipment Mode",
        "Vendor INCO Term",
        "Manufacturing Site",
        "Fulfill Via"
    ]
    
    for col in categorical_columns:
        if col in df_sub.columns:
            df_sub[col] = df_sub[col].fillna("Unknown")
    
    # Save processed subset
    print("\n[7/8] Saving processed dataset...")
    df_sub.to_csv(PROCESSED_DATA_PATH, index=False)
    
    print(f"\n[8/8] COMPLETED!")
    print(f"Processed dataset saved to: {PROCESSED_DATA_PATH}")
    print(f"Final subset shape: {df_sub.shape}")
    print("=" * 80)


if __name__ == "__main__":
    main()
