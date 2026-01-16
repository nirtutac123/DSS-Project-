# SCMS DSS Project
## Predicting Supply Chain Disruptions in the Life Science Sector

This repository contains the complete implementation of a Decision Support System (DSS) for predicting supply chain disruptions in the life science sector of the manufacturing industry using machine learning.

## Dataset

**Source:** [Supply Chain Shipment Pricing Data - Kaggle](https://www.kaggle.com/datasets/divyeshardeshana/supply-chain-shipment-pricing-data)

Dataset includes SCMS delivery history with 33 columns covering shipment details, delivery dates, costs, vendors, and more.

## Project Structure

```
DSS_Technical/
│
├── data/
│   ├── raw/
│   │   └── SCMS_Delivery_History_Dataset.csv    # Original raw dataset
│   └── processed/
│       ├── scms_subset_for_dss.csv              # Stage 1 output
│       ├── scms_with_risk_scores.csv            # Stage 3 output
│       └── scms_dss_output.csv                  # Stage 4 output (Final DSS output)
│
├── notebooks/                                    # Python scripts (converted from notebooks)
│   ├── 01_subsetting.ipynb                      # Original notebook (reference)
│   ├── 01_subsetting.py                         # ✓ Python script - Data subsetting
│   ├── 02_eda.ipynb                             # Original notebook (reference)
│   ├── 02_eda.py                                # ✓ Python script - Exploratory analysis
│   ├── 03_model.ipynb                           # Original notebook (reference)
│   ├── 03_model.py                              # ✓ Python script - ML model
│   ├── 04_dss_decision_logic.ipynb              # Original notebook (reference)
│   └── 04_dss_decision_logic.py                 # ✓ Python script - DSS logic
│
├── app/
│   └── streamlit_app.py                         # Streamlit dashboard
│
├── run_pipeline.py                              # ✓ Main pipeline runner
└── README.md                                    # This file
```

## Pipeline Stages

### Stage 1: Data Subsetting (`01_subsetting.py`)
- Loads raw SCMS delivery data
- Parses delivery-related dates
- Calculates delay metrics (delay_days, disruption_flag, delay_severity)
- Applies subsetting criteria (time window, top countries, modes, vendors)
- Handles missing values
- **Output:** `scms_subset_for_dss.csv`

### Stage 2: Exploratory Data Analysis (`02_eda.py`)
- Analyzes disruption patterns by country, vendor, and shipment mode
- Generates visualizations (histograms, bar charts)
- Identifies decision-relevant patterns
- **Output:** Visualizations saved to `data/processed/`

### Stage 3: Machine Learning Model (`03_model.py`)
- Trains logistic regression model to predict disruption risk
- Features: Country, Shipment Mode, Vendor, Freight Cost, Weight
- Generates risk probabilities and risk levels (low/medium/high)
- Evaluates model performance (ROC-AUC, classification metrics)
- **Output:** `scms_with_risk_scores.csv`

### Stage 4: DSS Decision Logic (`04_dss_decision_logic.py`)
- Applies decision rules to convert risk levels into actions
- Generates recommended priorities (P1-Immediate, P2-Watchlist, P3-Normal)
- Creates actionable recommendations for operations managers
- **Output:** `scms_dss_output.csv` (Final DSS output for dashboard)

### Stage 5: Streamlit Dashboard (`app/streamlit_app.py`)
- Interactive dashboard for decision support
- Filters by country, vendor, shipment mode, risk level
- KPI metrics and visualizations
- Decision table with recommended actions
- CSV export functionality

## How to Run

### Option 1: Run Complete Pipeline

Execute all stages in sequence:

```bash
python run_pipeline.py
```

### Option 2: Run Specific Stages

Run a single stage:
```bash
python run_pipeline.py --stage 1    # Run only stage 1
python run_pipeline.py --stage 3    # Run only stage 3
```

Run a range of stages:
```bash
python run_pipeline.py --stage 1-3  # Run stages 1, 2, and 3
python run_pipeline.py --stage 2-4  # Run stages 2, 3, and 4
```

Skip EDA (useful for quick runs):
```bash
python run_pipeline.py --skip-eda   # Run all stages except stage 2
```

### Option 3: Run Individual Scripts

```bash
cd notebooks
python 01_subsetting.py
python 02_eda.py
python 03_model.py
python 04_dss_decision_logic.py
```

### Launch Streamlit Dashboard

After running the pipeline (at least stages 1, 3, and 4):

```bash
streamlit run app/streamlit_app.py
```

The dashboard will open in your browser at `http://localhost:8501`

## Requirements

Install required packages:

```bash
pip install pandas numpy matplotlib scikit-learn streamlit
```

## Key Features

✓ **Converted Jupyter Notebooks to Python Scripts**: All analysis is now reproducible via Python scripts  
✓ **Automated Pipeline**: Single command execution with `run_pipeline.py`  
✓ **Modular Architecture**: Each stage is independent and can be run separately  
✓ **Decision Support System**: Clear risk levels and actionable recommendations  
✓ **Interactive Dashboard**: Streamlit app for real-time decision support  
✓ **Comprehensive Logging**: Progress tracking and error reporting  

## Outputs

The pipeline generates the following key outputs in `data/processed/`:

1. **scms_subset_for_dss.csv** - Cleaned and scoped dataset
2. **scms_with_risk_scores.csv** - Dataset with ML risk predictions
3. **scms_dss_output.csv** - Final DSS output with recommendations (used by dashboard)
4. **Visualizations** - Distribution plots, ROC curve, disruption analysis charts

## Usage Example

```bash
# Step 1: Run the complete pipeline
python run_pipeline.py

# Step 2: Launch the dashboard
streamlit run app/streamlit_app.py

# Step 3: Use the dashboard to:
#   - Filter shipments by country, vendor, mode
#   - Identify high-risk shipments (P1 - Immediate priority)
#   - Review recommended actions
#   - Export filtered results as CSV
```

## Notes

- Original Jupyter notebooks (.ipynb) are preserved for reference
- Python scripts (.py) are the working versions used in production
- The Streamlit dashboard expects `scms_dss_output.csv` from Stage 4
- EDA visualizations are saved but don't affect downstream stages

## Contact

For questions or issues related to this DSS implementation, please refer to the project documentation.
