"""
Stage 4 — DSS Decision Logic

Objective:
    This script translates the ML risk outputs (risk probability and risk level)
    into actionable decision recommendations.

    The DSS logic here is intentionally simple:
    - High risk → immediate action
    - Medium risk → monitoring
    - Low risk → no action

Key Operations:
    - Load risk-scored dataset from Stage 3
    - Apply decision rules to convert risk levels to actions
    - Generate recommended priorities
    - Create DSS output table with actionable recommendations
    - Save DSS-ready dataset

Input:
    data/processed/scms_with_risk_scores.csv

Output:
    data/processed/scms_dss_output.csv
    
    The output contains:
    - risk_probability
    - risk_level
    - recommended_action
    - recommended_priority
"""

import pandas as pd
import numpy as np
from pathlib import Path


def dss_recommendation(risk_level: str) -> str:
    """
    Convert risk level into a human-readable recommended action.
    
    Args:
        risk_level: Risk level string ('high', 'medium', or 'low')
        
    Returns:
        Recommended action string
    """
    risk_level = str(risk_level).lower().strip()
    
    if risk_level == "high":
        return "Escalate: prioritize shipment, notify operations manager, and consider alternative routing"
    elif risk_level == "medium":
        return "Monitor: track shipment more frequently and prepare a contingency plan"
    else:
        return "No action: normal monitoring is sufficient"


def dss_priority(risk_level: str) -> str:
    """
    Convert risk level into an operational priority label.
    
    Args:
        risk_level: Risk level string ('high', 'medium', or 'low')
        
    Returns:
        Priority label string
    """
    risk_level = str(risk_level).lower().strip()
    
    if risk_level == "high":
        return "P1 - Immediate"
    elif risk_level == "medium":
        return "P2 - Watchlist"
    else:
        return "P3 - Normal"


def main():
    print("=" * 80)
    print("STAGE 4: DSS Decision Logic")
    print("=" * 80)
    
    # Define paths
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    PROCESSED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "scms_with_risk_scores.csv"
    OUTPUT_PATH = PROJECT_ROOT / "data" / "processed" / "scms_dss_output.csv"
    
    # Load risk-scored dataset
    print("\n[1/7] Loading risk-scored dataset...")
    df = pd.read_csv(PROCESSED_DATA_PATH)
    print(f"Loaded dataset shape: {df.shape}")
    
    # Validate required columns
    print("\n[2/7] Validating required DSS input columns...")
    required_cols = ["risk_probability", "risk_level"]
    missing = [c for c in required_cols if c not in df.columns]
    
    if missing:
        raise ValueError(f"Missing required DSS input columns: {missing}")
    
    print(f"OK — Required columns exist: {required_cols}")
    print(df[required_cols].head())
    
    # Apply DSS decision rules
    print("\n[3/7] Applying DSS decision rules...")
    df["recommended_action"] = df["risk_level"].astype(str).str.lower().apply(dss_recommendation)
    df["recommended_priority"] = df["risk_level"].astype(str).str.lower().apply(dss_priority)
    
    print("\nSample of DSS recommendations:")
    print(df[["risk_level", "risk_probability", "recommended_priority", "recommended_action"]].head(10))
    
    # Analyze decision distribution
    print("\n[4/7] Analyzing decision distribution...")
    summary = df["risk_level"].value_counts(dropna=False)
    print("Risk level distribution:")
    print(summary)
    
    priority_summary = df["recommended_priority"].value_counts()
    print("\nPriority distribution:")
    print(priority_summary)
    
    # Select columns for DSS output
    print("\n[5/7] Preparing DSS output table...")
    cols_to_show = [
        "Country",
        "Shipment Mode",
        "Vendor",
        "Freight Cost (USD)",
        "Weight (Kilograms)",
        "risk_probability",
        "risk_level",
        "recommended_priority",
        "recommended_action",
    ]
    
    existing_cols = [c for c in cols_to_show if c in df.columns]
    dss_output = df[existing_cols].copy()
    
    print(f"DSS output columns: {existing_cols}")
    print("\nSample DSS output:")
    print(dss_output.head(10))
    
    # Highlight high-risk cases
    print("\n[6/7] Identifying high-risk cases...")
    high_risk_cases = dss_output[dss_output["risk_level"].astype(str).str.lower() == "high"].copy()
    print(f"High risk cases: {high_risk_cases.shape[0]}")
    
    if high_risk_cases.shape[0] > 0:
        print("\nSample high-risk cases (top 10):")
        print(high_risk_cases.head(10))
    
    # Save DSS output
    print("\n[7/7] Saving DSS output...")
    dss_output.to_csv(OUTPUT_PATH, index=False)
    print(f"DSS output saved to: {OUTPUT_PATH}")
    print(f"Output shape: {dss_output.shape}")
    
    # Summary statistics
    print("\n" + "=" * 80)
    print("STAGE 4: COMPLETED!")
    print("=" * 80)
    print("\nDSS Summary:")
    print(f"- Total shipments analyzed: {len(dss_output)}")
    print(f"- High priority (P1): {(dss_output['recommended_priority'] == 'P1 - Immediate').sum()}")
    print(f"- Medium priority (P2): {(dss_output['recommended_priority'] == 'P2 - Watchlist').sum()}")
    print(f"- Low priority (P3): {(dss_output['recommended_priority'] == 'P3 - Normal').sum()}")
    print("\nNext step: Use the DSS output in the Streamlit dashboard for visualization and decision support.")
    print("=" * 80)


if __name__ == "__main__":
    main()
