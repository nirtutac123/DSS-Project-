"""
Machine Learning Model – Risk Prediction

This script builds a logistic regression model to predict shipment disruption risk.

Objective:
    - Train a classification model to predict disruption_flag
    - Generate risk probabilities for each shipment
    - Create risk level buckets (low/medium/high)
    - Export risk-scored dataset for DSS decision logic

Key Operations:
    - Load processed subset data
    - Feature engineering and selection
    - Train/test split with stratification
    - Build sklearn pipeline with preprocessing
    - Train logistic regression model
    - Evaluate model performance
    - Generate risk scores and risk levels
    - Save risk-scored dataset

Input:
    data/processed/scms_subset_for_dss.csv

Output:
    data/processed/scms_with_risk_scores.csv
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, RocCurveDisplay


def risk_bucket(p):
    """Convert probability to risk level bucket"""
    if p >= 0.70:
        return "high"
    elif p >= 0.40:
        return "medium"
    else:
        return "low"


def main():
    print("=" * 80)
    print("STAGE 3: Machine Learning Model – Risk Prediction")
    print("=" * 80)
    
    # Define paths
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    DATA_PATH = PROJECT_ROOT / "data" / "processed" / "scms_subset_for_dss.csv"
    OUTPUT_PATH = PROJECT_ROOT / "data" / "processed" / "scms_with_risk_scores.csv"
    
    # Load data
    print("\n[1/13] Loading processed dataset...")
    df = pd.read_csv(DATA_PATH)
    print(f"Loaded dataset shape: {df.shape}")
    
    # Validate target column
    print("\n[2/13] Validating target column...")
    target_col = "disruption_flag"
    assert target_col in df.columns, "Target column not found!"
    
    print("Target distribution:")
    print(df[target_col].value_counts(dropna=False))
    print(f"\nTarget mean (disruption rate): {df[target_col].mean():.3f}")
    
    # Feature selection
    print("\n[3/13] Selecting features...")
    candidate_features = [
        "Country",
        "Shipment Mode",
        "Vendor",
        "Freight Cost (USD)",
        "Weight (Kilograms)"
    ]
    
    # Keep only columns that actually exist in the dataset
    feature_cols = [c for c in candidate_features if c in df.columns]
    print(f"Selected feature columns: {feature_cols}")
    
    X = df[feature_cols].copy()
    y = df[target_col].copy()
    
    # Train/test split
    print("\n[4/13] Splitting data into train/test sets...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.25,
        random_state=42,
        stratify=y
    )
    
    print(f"Train shape: {X_train.shape}, Test shape: {X_test.shape}")
    
    # Preprocessing pipeline
    print("\n[5/13] Building preprocessing pipeline...")
    categorical_cols = [c for c in ["Country", "Shipment Mode", "Vendor"] if c in feature_cols]
    numeric_cols = [c for c in ["Freight Cost (USD)", "Weight (Kilograms)"] if c in feature_cols]
    
    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_cols),
            ("num", "passthrough", numeric_cols)
        ],
        remainder="drop"
    )
    
    print(f"Categorical: {categorical_cols}")
    print(f"Numeric: {numeric_cols}")
    
    # Build model pipeline
    print("\n[6/13] Building model pipeline...")
    model = LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
        solver="lbfgs"
    )
    
    clf = Pipeline(steps=[
        ("preprocess", preprocessor),
        ("model", model)
    ])
    
    # Train model
    print("\n[7/13] Training logistic regression model...")
    clf.fit(X_train, y_train)
    print("Training complete.")
    
    # Make predictions on test set
    print("\n[8/13] Making predictions on test set...")
    y_pred = clf.predict(X_test)
    
    print("\nClassification report:")
    print(classification_report(y_test, y_pred))
    
    cm = confusion_matrix(y_test, y_pred)
    print("\nConfusion matrix:")
    print(cm)
    
    # Calculate ROC-AUC
    print("\n[9/13] Calculating ROC-AUC score...")
    y_proba = clf.predict_proba(X_test)[:, 1]
    auc = roc_auc_score(y_test, y_proba)
    print(f"ROC-AUC: {auc:.3f}")
    
    # Plot ROC curve
    fig, ax = plt.subplots(figsize=(8, 6))
    RocCurveDisplay.from_predictions(y_test, y_proba, ax=ax)
    plt.title("ROC Curve (Logistic Regression)")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(PROJECT_ROOT / "data" / "processed" / "roc_curve.png", dpi=100)
    print("Saved: roc_curve.png")
    plt.close()
    
    # Generate predictions for full dataset
    print("\n[10/13] Generating risk scores for full dataset...")
    y_pred_full = clf.predict(X)
    y_proba_full = clf.predict_proba(X)[:, 1]
    
    # Create results dataframe
    print("\n[11/13] Creating risk-scored dataset...")
    results = X.copy()
    results["actual_disruption"] = y.values
    results["predicted_disruption"] = y_pred_full
    results["risk_probability"] = y_proba_full
    
    # Apply risk bucketing
    results["risk_level"] = results["risk_probability"].apply(risk_bucket)
    
    print("\nRisk level distribution:")
    print(results["risk_level"].value_counts())
    
    print("\nSample of risk-scored data:")
    print(results.head(10))
    
    # Save risk-scored dataset
    print("\n[12/13] Saving risk-scored dataset...")
    results.to_csv(OUTPUT_PATH, index=False)
    print(f"Saved to: {OUTPUT_PATH}")
    print(f"Output shape: {results.shape}")
    
    # Summary
    print("\n[13/13] Model summary:")
    print(f"- ROC-AUC: {auc:.3f}")
    print(f"- High risk cases: {(results['risk_level'] == 'high').sum()}")
    print(f"- Medium risk cases: {(results['risk_level'] == 'medium').sum()}")
    print(f"- Low risk cases: {(results['risk_level'] == 'low').sum()}")
    print("\nDSS-ready outputs created:")
    print("- risk_probability: probability of disruption (delay)")
    print("- risk_level: low/medium/high risk bucket for decision rules (Stage 4)")
    print("\nNext step: define decision rules and recommended actions based on risk_level + context.")
    
    print("\n" + "=" * 80)
    print("STAGE 3: COMPLETED!")
    print("=" * 80)


if __name__ == "__main__":
    main()
