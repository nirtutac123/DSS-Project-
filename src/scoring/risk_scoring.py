from pathlib import Path
import yaml
import pandas as pd
import joblib
import numpy as np


def load_paths(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def assign_risk_level(p: float) -> str:
    if p < 0.30:
        return "Low"
    elif p < 0.60:
        return "Medium"
    else:
        return "High"


def main():
    root = Path(__file__).resolve().parents[2]
    paths = load_paths(root / "config" / "paths.yaml")

    data_path = root / paths["data"]["processed"] / "scms_model_input.csv"
    model_path = root / paths["models"] / "baseline_logistic_model.pkl"
    out_path = root / paths["data"]["processed"] / "scms_with_risk.csv"

    df = pd.read_csv(data_path)

    pipe = joblib.load(model_path)

    X = df.drop(columns=["late_flag", "delay_days", "delay_bucket"], errors="ignore")

    # Probability of class = 1 (late)
    risk_score = pipe.predict_proba(X)[:, 1]

    df["risk_score"] = risk_score
    df["risk_level"] = df["risk_score"].apply(assign_risk_level)

    df.to_csv(out_path, index=False)


if __name__ == "__main__":
    main()