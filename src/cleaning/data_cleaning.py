from __future__ import annotations

from datetime import datetime
from pathlib import Path
import pandas as pd

try:
    import yaml
except ImportError as e:
    raise ImportError("Missing dependency: pyyaml. Install with: pip install pyyaml") from e


# ---------------- CONFIG ----------------
DATASET_FILENAME = "SCMS_Delivery_History_Dataset.csv"

DATE_COLS = [
    "Scheduled Delivery Date",
    "Delivered to Client Date",
    "Delivery Recorded Date",
]

MIXED_NUMERIC_COLS = [
    "Weight (Kilograms)",
    "Freight Cost (USD)",
    "Line Item Insurance (USD)",
]
# ---------------------------------------


def find_project_root(start: Path) -> Path:
    """
    Find project root by walking upwards until config/paths.yaml is found.
    This keeps everything relative and reproducible.
    """
    cur = start.resolve()
    for _ in range(12):  # safety limit
        if (cur / "config" / "paths.yaml").exists():
            return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    raise FileNotFoundError(
        "Could not locate project root. Expected to find: config/paths.yaml\n"
        f"Start path: {start.resolve()}"
    )


def load_paths(project_root: Path) -> dict:
    paths_file = project_root / "config" / "paths.yaml"
    with open(paths_file, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def find_dataset_fallback(project_root: Path, filename: str) -> Path | None:
    """
    If the expected raw location doesn't have the file, search the whole project.
    Useful when the dataset was previously stored in another folder.
    """
    matches = list(project_root.rglob(filename))
    if not matches:
        return None

    # Prefer something under data/raw if present
    for p in matches:
        norm = str(p).replace("\\", "/")
        if "/data/raw/" in norm:
            return p

    return matches[0]


def safe_to_datetime(series: pd.Series) -> pd.Series:
    """Convert to datetime; invalid parsing becomes NaT."""
    return pd.to_datetime(series, errors="coerce")


def safe_to_float_mixed(series: pd.Series) -> pd.Series:
    """
    Convert mixed text/number columns to float:
    - numeric values preserved
    - text values -> NaN
    - valid zeros preserved
    """
    s = series.astype("string")

    cleaned = (
        s.str.replace(r"[,\s]", "", regex=True)
         .str.replace(r"[$€£]", "", regex=True)
    )

    return pd.to_numeric(cleaned, errors="coerce")


def main() -> None:
    # 1) Resolve project root + load central paths
    project_root = find_project_root(Path(__file__).parent)
    cfg = load_paths(project_root)

    raw_dir = project_root / cfg["data"]["raw"]
    interim_dir = project_root / cfg["data"]["interim"]
    reports_cleaning_dir = project_root / cfg["reports"]["cleaning"]

    # 2) Define input + outputs (as required)
    data_file = raw_dir / DATASET_FILENAME
    out_csv = interim_dir / "scms_clean.csv"
    out_txt = reports_cleaning_dir / "cleaning_summary.txt"

    # 3) Fallback: if dataset not in raw, search entire project
    if not data_file.exists():
        alt = find_dataset_fallback(project_root, DATASET_FILENAME)
        if alt is None:
            raise FileNotFoundError(
                f"Input CSV not found.\n"
                f"- Expected: {data_file}\n"
                f"- Also searched project for: {DATASET_FILENAME} (no match)"
            )
        data_file = alt

    # 4) Ensure output folders exist
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    out_txt.parent.mkdir(parents=True, exist_ok=True)

    # 5) Read + clean
    df = pd.read_csv(data_file)
    start_rows, start_cols = df.shape

    log: list[str] = []
    log.append("DATA CLEANING SUMMARY")
    log.append("-" * 80)
    log.append(f"Generated: {datetime.now().isoformat(timespec='seconds')}")
    log.append(f"Source file: {data_file}")
    log.append(f"Initial shape: {start_rows} rows x {start_cols} columns")
    log.append("")

    # ---------------- DATE CONVERSIONS ----------------
    log.append("1) DATE CONVERSIONS")
    log.append("-" * 80)

    for col in DATE_COLS:
        if col not in df.columns:
            log.append(f"[SKIP] Column not found: {col}")
            continue

        before_nonnull = int(df[col].notna().sum())
        df[col] = safe_to_datetime(df[col])
        after_nonnull = int(df[col].notna().sum())

        log.append(
            f"{col}: non-null before={before_nonnull}, "
            f"non-null after(datetime)={after_nonnull}"
        )

    log.append("")

    # ---------------- MIXED NUMERIC CONVERSIONS ----------------
    log.append("2) MIXED NUMERIC CONVERSIONS")
    log.append("-" * 80)

    for col in MIXED_NUMERIC_COLS:
        if col not in df.columns:
            log.append(f"[SKIP] Column not found: {col}")
            continue

        before_nonnull = int(df[col].notna().sum())

        converted = safe_to_float_mixed(df[col])
        after_nonnull = int(converted.notna().sum())
        zeros_after = int((converted == 0).sum())

        df[col] = converted.astype("float64")

        log.append(
            f"{col}: non-null before={before_nonnull}, "
            f"non-null after(float)={after_nonnull}, "
            f"zeros preserved={zeros_after}"
        )

    log.append("")

    # ---------------- GUARANTEES ----------------
    log.append("3) CLEANING GUARANTEES")
    log.append("-" * 80)
    log.append("- No rows were dropped.")
    log.append("- No missing values were imputed.")
    log.append("- Text values in numeric-like columns were converted to NaN.")
    log.append("- Valid zero values were preserved.")

    end_rows, end_cols = df.shape
    log.append("")
    log.append(f"Final shape: {end_rows} rows x {end_cols} columns")

    # ---------------- SAVE OUTPUTS ----------------
    df.to_csv(out_csv, index=False)
    with open(out_txt, "w", encoding="utf-8") as f:
        f.write("\n".join(log))

    print("Cleaning completed successfully.")
    print(f"- Project root: {project_root}")
    print(f"- Input:        {data_file}")
    print(f"- Output CSV:   {out_csv}")
    print(f"- Output TXT:   {out_txt}")


if __name__ == "__main__":
    main()