from __future__ import annotations

from pathlib import Path
import yaml
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.impute import SimpleImputer


DATASET_FILENAME = "scms_model_input.csv"
MODEL_FILENAME = "baseline_logistic_model.pkl"
FEATURES_FILENAME = "model_features.txt"


def find_project_root(start: Path) -> Path:
    """Walk upwards until config/paths.yaml is found."""
    cur = start.resolve()
    for _ in range(12):
        if (cur / "config" / "paths.yaml").exists():
            return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    raise FileNotFoundError(
        "Could not locate project root. Expected to find: config/paths.yaml\n"
        f"Start path: {start.resolve()}"
    )


def load_paths(config_path: Path) -> dict:
    with config_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_onehot_encoder() -> OneHotEncoder:
    """scikit-learn compatibility: sparse_output (new) vs sparse (old)."""
    try:
        return OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    except TypeError:
        return OneHotEncoder(handle_unknown="ignore", sparse=False)


def safe_get_feature_names(prep: ColumnTransformer) -> list[str]:
    """Try to get expanded feature names; fallback to original columns."""
    try:
        names = prep.get_feature_names_out()
        return [str(n) for n in names]
    except Exception:
        out: list[str] = []
        try:
            for name, trans, cols in prep.transformers_:
                if name == "remainder" and trans == "drop":
                    continue
                if isinstance(cols, (list, tuple)):
                    out.extend([str(c) for c in cols])
        except Exception:
            pass
        return out


def main() -> None:
    # Root + paths
    root = find_project_root(Path(__file__).parent)
    paths = load_paths(root / "config" / "paths.yaml")

    data_path = root / paths["data"]["processed"] / DATASET_FILENAME
    model_dir = root / paths["models"]
    model_dir.mkdir(parents=True, exist_ok=True)

    if not data_path.exists():
        raise FileNotFoundError(
            f"Model input CSV not found at: {data_path}\n"
            "Check your pipeline output and paths.yaml (data.processed)."
        )

    df = pd.read_csv(data_path)

    # Target
    if "late_flag" not in df.columns:
        raise KeyError("Target column 'late_flag' not found in scms_model_input.csv")

    y = df["late_flag"]
    X = df.drop(columns=["late_flag", "delay_days", "delay_bucket"], errors="ignore")

    # Column types
    cat_cols = X.select_dtypes(include=["object", "string"]).columns.tolist()
    num_cols = X.select_dtypes(exclude=["object", "string"]).columns.tolist()

    ohe = build_onehot_encoder()

    # Pipelines with imputers (THIS FIXES NaN ISSUE)
    cat_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("ohe", ohe),
        ]
    )

    num_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", cat_pipe, cat_cols),
            ("num", num_pipe, num_cols),
        ],
        remainder="drop",
    )

    model = LogisticRegression(
        max_iter=1000,
        class_weight="balanced",
        random_state=42,
    )

    pipe = Pipeline(
        steps=[
            ("prep", preprocessor),
            ("model", model),
        ]
    )

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=42
    )

    pipe.fit(X_train, y_train)

    # Save model
    model_path = model_dir / MODEL_FILENAME
    joblib.dump(pipe, model_path)

    # Save feature names
    feature_names = safe_get_feature_names(pipe.named_steps["prep"])
    (model_dir / FEATURES_FILENAME).write_text("\n".join(feature_names), encoding="utf-8")

    print("Training completed successfully.")
    print(f"- Project root: {root}")
    print(f"- Input:        {data_path}")
    print(f"- Model saved:  {model_path}")
    print(f"- Features:     {model_dir / FEATURES_FILENAME}")
    print(f"- Train size:   {len(X_train)}")
    print(f"- Test size:    {len(X_test)}")
    print(f"- #cat cols:    {len(cat_cols)}")
    print(f"- #num cols:    {len(num_cols)}")


if __name__ == "__main__":
    main()