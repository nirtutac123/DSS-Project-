from pathlib import Path
import yaml
import pandas as pd


def load_paths(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def main():
    root = Path(__file__).resolve().parents[2]
    paths = load_paths(root / "config" / "paths.yaml")

    in_path = root / paths["data"]["processed"] / "scms_with_risk.csv"
    mart_dir = root / paths["data"]["marts"]
    mart_dir.mkdir(exist_ok=True)

    df = pd.read_csv(in_path)

    # -------------------------------------------------
    # Country-level risk
    # -------------------------------------------------
    mart_country = (
        df.groupby("Country")
        .agg(
            shipments=("risk_score", "count"),
            avg_risk=("risk_score", "mean"),
            high_risk_share=("risk_level", lambda x: (x == "High").mean()),
        )
        .reset_index()
    )
    mart_country.to_csv(mart_dir / "mart_country_risk.csv", index=False)

    # -------------------------------------------------
    # Shipment Mode risk
    # -------------------------------------------------
    mart_mode = (
        df.groupby("Shipment Mode")
        .agg(
            shipments=("risk_score", "count"),
            avg_risk=("risk_score", "mean"),
            high_risk_share=("risk_level", lambda x: (x == "High").mean()),
        )
        .reset_index()
    )
    mart_mode.to_csv(mart_dir / "mart_shipment_mode_risk.csv", index=False)

    # -------------------------------------------------
    # Time-based risk (monthly)
    # -------------------------------------------------
    if "scheduled_year" in df.columns and "scheduled_month" in df.columns:
        mart_time = (
            df.groupby(["scheduled_year", "scheduled_month"])
            .agg(
                shipments=("risk_score", "count"),
                avg_risk=("risk_score", "mean"),
                high_risk_share=("risk_level", lambda x: (x == "High").mean()),
            )
            .reset_index()
        )
        mart_time.to_csv(mart_dir / "mart_time_risk.csv", index=False)


if __name__ == "__main__":
    main()