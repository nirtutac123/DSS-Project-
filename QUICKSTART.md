# Quick Start Guide - SCMS DSS Project

## 🚀 Getting Started (3 Simple Steps)

### Step 1: Install Dependencies
```bash
pip install pandas numpy matplotlib scikit-learn streamlit
```

### Step 2: Run the Complete Pipeline
```bash
python run_pipeline.py
```

This will execute all 4 stages:
- ✓ Stage 1: Data Subsetting
- ✓ Stage 2: EDA (optional, can skip with `--skip-eda`)
- ✓ Stage 3: ML Model Training
- ✓ Stage 4: DSS Decision Logic

### Step 3: Launch Dashboard
```bash
streamlit run app/streamlit_app.py
```

The dashboard opens at: http://localhost:8501

---

## 📁 What Gets Generated?

After running the pipeline, you'll have:

```
data/processed/
├── scms_subset_for_dss.csv           # Stage 1: Cleaned data
├── scms_with_risk_scores.csv         # Stage 3: ML predictions
├── scms_dss_output.csv               # Stage 4: Final DSS output ⭐
└── [visualization files].png         # Stage 2: Analysis charts
```

The **scms_dss_output.csv** is what the Streamlit dashboard uses!

---

## 🎯 Common Tasks

### Run Only Specific Stages
```bash
# Run only stage 1 (data preparation)
python run_pipeline.py --stage 1

# Run stages 1 and 3 (skip EDA and DSS logic)
python run_pipeline.py --stage 1-3

# Run everything but skip EDA (faster)
python run_pipeline.py --skip-eda
```

### Run Individual Scripts Manually
```bash
cd notebooks
python 01_subsetting.py          # Creates scms_subset_for_dss.csv
python 02_eda.py                 # Generates visualizations
python 03_model.py               # Creates scms_with_risk_scores.csv
python 04_dss_decision_logic.py  # Creates scms_dss_output.csv
```

---

## 📊 Understanding the Dashboard

Once the dashboard is running, you can:

1. **Filter Shipments**: Use sidebar to filter by country, vendor, mode, risk level
2. **View KPIs**: See total shipments, average risk, high-risk count
3. **Analyze Charts**: Risk distribution and top risk probabilities
4. **Review Decisions**: Decision table with recommended actions
5. **Export Data**: Download filtered results as CSV

---

## 🔍 Output Files Explained

| File | Description | Used By |
|------|-------------|---------|
| `scms_subset_for_dss.csv` | Cleaned, scoped dataset with delay metrics | Stage 2, 3 |
| `scms_with_risk_scores.csv` | Dataset with ML risk predictions | Stage 4 |
| `scms_dss_output.csv` | **Final DSS output** with actions & priorities | **Dashboard** ⭐ |

---

## 💡 Tips

- **First Time**: Run `python run_pipeline.py` to generate all outputs
- **Quick Iteration**: Use `python run_pipeline.py --stage 4` if you only changed DSS logic
- **Skip Slow Stages**: Use `--skip-eda` to skip visualization generation
- **Dashboard Only**: If outputs exist, directly run `streamlit run app/streamlit_app.py`

---

## ⚠️ Troubleshooting

**Error: "File not found: scms_dss_output.csv"**
- Solution: Run `python run_pipeline.py` to generate the output file

**Error: "Missing required columns"**
- Solution: Ensure you ran stages 1, 3, and 4 in order

**Dashboard shows no data**
- Solution: Check that `data/processed/scms_dss_output.csv` exists and has data

**Import errors**
- Solution: Install dependencies: `pip install pandas numpy matplotlib scikit-learn streamlit`

---

## 📝 Pipeline Flow

```
Raw Data (SCMS_Delivery_History_Dataset.csv)
    ↓
[Stage 1] 01_subsetting.py
    ↓
scms_subset_for_dss.csv
    ↓
[Stage 2] 02_eda.py (optional)
    ↓
[Stage 3] 03_model.py
    ↓
scms_with_risk_scores.csv
    ↓
[Stage 4] 04_dss_decision_logic.py
    ↓
scms_dss_output.csv ⭐
    ↓
[Dashboard] streamlit_app.py
```

---

## 🎓 For Your Professor

**Key Points:**
- ✅ All Jupyter notebooks have been converted to Python scripts
- ✅ Complete pipeline can be run with a single command: `python run_pipeline.py`
- ✅ Original project structure preserved (no files replaced)
- ✅ DSS output is displayed in Streamlit dashboard
- ✅ Modular design allows running individual stages
- ✅ Comprehensive logging and error handling

**Demo Flow:**
1. Show `python run_pipeline.py` execution
2. Launch dashboard: `streamlit run app/streamlit_app.py`
3. Filter high-risk shipments in the dashboard
4. Show recommended actions and priorities
5. Export decision table as CSV

---

**Need Help?** Check the full [README.md](README.md) for detailed documentation.
