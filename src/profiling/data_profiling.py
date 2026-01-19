from __future__ import annotations

from datetime import datetime
from pathlib import Path
import pandas as pd

# Optional dependency: PyYAML
try:
    import yaml
except ImportError as e:
    raise ImportError(
        "Missing dependency: pyyaml\n"
        "Install with: pip install pyyaml"
    ) from e


# ---------------- SETTINGS ----------------
KEY_COL = "ID"          # for duplicate check (if exists)
SAMPLE_N = 200          # sample size for anomaly detection
THRESHOLD = 0.85        # ratio threshold for numeric/date-like detection

DATASET_FILENAME = "SCMS_Delivery_History_Dataset.csv"
OUTPUT_FILENAME = "dataset_profiling_summary.txt"
# ------------------------------------------


def find_project_root(start: Path) -> Path:
    """
    Find the project root by walking upwards until config/paths.yaml is found.
    This makes the script robust regardless of where it is executed from.
    """
    cur = start.resolve()
    for _ in range(10):  # safety limit
        if (cur / "config" / "paths.yaml").exists():
            return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    raise FileNotFoundError(
        "Could not locate project root. Expected to find: config/paths.yaml\n"
        f"Start path was: {start.resolve()}"
    )


def load_paths_yaml(project_root: Path) -> dict:
    paths_file = project_root / "config" / "paths.yaml"
    with open(paths_file, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def hr(title: str) -> str:
    return f"\n{title}\n" + "-" * 80 + "\n"


def pct(part: int, whole: int) -> str:
    if whole <= 0:
        return "0.00%"
    return f"{(part / whole) * 100:.2f}%"


def looks_numeric(series: pd.Series) -> bool:
    """Object column is numeric-like if most sampled values parse to numbers."""
    s = series.dropna().astype(str).head(SAMPLE_N)
    if s.empty:
        return False

    cleaned = (
        pd.Series(s)
        .str.replace(r"[,\s]", "", regex=True)
        .str.replace(r"[$€£]", "", regex=True)
    )
    parsed = pd.to_numeric(cleaned, errors="coerce")
    return float(parsed.notna().mean()) >= THRESHOLD


def looks_date(series: pd.Series) -> bool:
    """Object column is date-like if most sampled values parse to datetime."""
    s = series.dropna().astype(str).head(SAMPLE_N)
    if s.empty:
        return False

    parsed = pd.to_datetime(s, errors="coerce")
    return float(parsed.notna().mean()) >= THRESHOLD


def main() -> None:
    # 1) Resolve project root reliably
    project_root = find_project_root(Path(__file__).parent)

    # 2) Load centralized paths
    cfg = load_paths_yaml(project_root)

    raw_dir = project_root / cfg["data"]["raw"]
    profiling_dir = project_root / cfg["reports"]["profiling"]

    data_file = raw_dir / DATASET_FILENAME
    out_file = profiling_dir / OUTPUT_FILENAME

    if not data_file.exists():
        raise FileNotFoundError(
            f"CSV not found at: {data_file}\n"
            "Check that the dataset is placed under data/raw/ and the filename is correct."
        )

    # Ensure output folder exists
    out_file.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(data_file)
    rows, cols = df.shape

    with open(out_file, "w", encoding="utf-8") as f:
        f.write("DATASET PROFILING REPORT\n")
        f.write(f"Generated: {datetime.now().isoformat(timespec='seconds')}\n")
        f.write(f"Source file: {data_file.name}\n")

        # 1) SHAPE
        f.write(hr("1) SHAPE"))
        f.write(f"Rows: {rows}\n")
        f.write(f"Columns: {cols}\n")

        # 2) COLUMNS + DTYPES (original order)
        f.write(hr("2) COLUMNS AND DATA TYPES (ORIGINAL ORDER)"))
        for i, c in enumerate(df.columns, start=1):
            f.write(f"{i:02d}. {c} -> {df[c].dtype}\n")

        # 3) MISSING (only non-zero)
        f.write(hr("3) MISSING VALUES (ONLY NON-ZERO)"))
        missing_count = df.isna().sum()
        missing_pct = (missing_count / max(rows, 1) * 100).round(2)

        nonzero = missing_count[missing_count > 0].sort_values(ascending=False)
        if nonzero.empty:
            f.write("No missing values detected.\n")
        else:
            for c in nonzero.index:
                f.write(f"{c} -> {int(missing_count[c])} ({float(missing_pct[c]):.2f}%)\n")

        # 4) DUPLICATES
        f.write(hr("4) DUPLICATES"))
        dup_rows = int(df.duplicated().sum())
        f.write(f"Duplicate FULL rows: {dup_rows} ({pct(dup_rows, rows)})\n")

        if KEY_COL in df.columns:
            dup_key = int(df[KEY_COL].duplicated().sum())
            f.write(f"Duplicate {KEY_COL}: {dup_key} ({pct(dup_key, rows)})\n")
        else:
            f.write(f"Key column '{KEY_COL}' not found; skipped key-duplicate check.\n")

        # 5) UNIQUE COUNTS (nunique, excluding NaN)
        f.write(hr("5) UNIQUE COUNTS (NUNIQUE, EXCLUDING NaN)"))
        nunique = df.nunique(dropna=True).sort_values(ascending=False)
        for c in nunique.index:
            f.write(f"{c} -> {int(nunique[c])}\n")

        # 6) TYPE ANOMALIES
        f.write(hr("6) TYPE ANOMALIES (OBJECT COLUMNS THAT LOOK NUMERIC/DATE)"))
        obj_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()

        numeric_like, date_like = [], []
        for c in obj_cols:
            s = df[c]
            if looks_numeric(s):
                numeric_like.append(c)
            if looks_date(s):
                date_like.append(c)

        f.write("Object columns that LOOK NUMERIC (suggest convert to float):\n")
        if numeric_like:
            for c in numeric_like:
                f.write(f"- {c}\n")
        else:
            f.write("- (none detected)\n")

        f.write("\nObject columns that LOOK LIKE DATES (suggest convert to datetime):\n")
        if date_like:
            for c in date_like:
                f.write(f"- {c}\n")
        else:
            f.write("- (none detected)\n")

        f.write(hr("END"))

    print("Profiling completed.")
    print(f"- Project root: {project_root}")
    print(f"- Input:        {data_file}")
    print(f"- Output:       {out_file}")


if __name__ == "__main__":
    main()