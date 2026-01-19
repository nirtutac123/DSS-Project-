# DSS – Supply Chain Disruption Risk Dashboard

## 1. Project Overview
This project implements an **end-to-end Decision Support System (DSS)** for analyzing and monitoring **supply chain delivery disruption risk**.  
The system transforms raw shipment data into **risk scores, aggregated risk indicators, and an interactive dashboard** to support managerial decision-making.

The project follows a **script-based, reproducible pipeline** and separates:
- data processing,
- analytical modeling,
- decision logic,
- and visualization.

---

## 2. Business Problem
Late deliveries in global supply chains create operational risk, financial loss, and reduced service quality.  
The key business questions addressed are:
- *Which shipments are at high risk of delay?*
- *Which shipment modes and countries contribute most to delay risk?*
- *How does delivery risk evolve over time?*

The goal is **risk awareness and prioritization**, not exact delay prediction.

---

## 3. Dataset
The project uses the **SCMS Delivery History Dataset**, containing historical shipment records with:
- scheduled and actual delivery dates,
- shipment modes,
- countries,
- vendors and product attributes,
- monetary values and quantities.

Raw data is stored unchanged in:
```
data/raw/SCMS_Delivery_History_Dataset.csv
```

---

## 4. DSS Pipeline Architecture

The project follows a clear, phase-based DSS pipeline:

1. **Data Profiling**  
   Understand structure, types, missing values, and distributions.

2. **Data Cleaning**  
   Safe type conversions and normalization without dropping rows or imputing values.

3. **Target & Delay Definition**  
   Creation of `delay_days` and binary `late_flag` based on delivery dates.

4. **Feature Engineering**  
   Generation of operational, temporal, and numeric features.

5. **Data Validation & Sanity Checks**  
   Visual and statistical verification of data and features.

6. **Baseline Modeling**  
   Interpretable logistic regression to estimate delay probability.

7. **Risk Scoring & Aggregation**  
   Transformation of model output into risk scores and dashboard-ready marts.

8. **Visualization (Dashboard)**  
   Interactive decision support interface using Streamlit.

Each phase is implemented as an independent Python script.

---

## 5. Folder Structure

```
dss-scms-disruption/
├── config/                 # Centralized path configuration
├── dashboards/             # Visualization layer (Streamlit, Tableau)
├── data/
│   ├── raw/                # Original dataset (unchanged)
│   ├── interim/            # Cleaned intermediate data
│   ├── processed/          # Feature & model-level datasets
│   └── marts/              # Dashboard-ready aggregated tables
├── models/                 # Trained model artifacts
├── reports/                # Text summaries and validation figures
├── src/                    # All pipeline scripts
│   ├── profiling/
│   ├── cleaning/
│   ├── features/
│   ├── validation/
│   ├── modeling/
│   ├── scoring/
│   └── marts/
├── README.md
└── requirements.txt
```

---

## 6. Modeling Approach

- **Target variable:** `late_flag` (1 = delayed, 0 = on-time or early)
- **Model:** Logistic Regression (baseline)
- **Reasoning:**
  - Interpretable
  - Stable
  - Suitable for DSS risk indication

The model output is a **probability of delay**, not a final decision.

Class imbalance is handled using `class_weight='balanced'`.

---

## 7. Risk Scoring Logic

Each shipment receives:
- **Risk Score:** Probability of late delivery (0–1)
- **Risk Level:**
  - Low   (< 0.30)
  - Medium (0.30–0.60)
  - High  (≥ 0.60)

Risk scores are aggregated into marts for:
- countries,
- shipment modes,
- time periods.

---

## 8. Dashboard (Decision Support Interface)

The Streamlit dashboard provides:
- KPI cards (total shipments, average risk, high-risk share),
- risk trends over time,
- risk drivers by shipment mode,
- risk hotspots by country,
- interactive filtering and CSV export.

The dashboard reads **only aggregated marts**, ensuring separation from the analytical pipeline.

Run the dashboard with:
```bash
streamlit run dashboards/streamlit/app.py
```

---

## 9. Design Principles

- No rows dropped during processing
- No artificial imputation
- Clear separation of concerns
- Reproducible, script-based execution
- Visualization independent from modeling

The project prioritizes **decision support quality** over model complexity.

---

## 10. How to Reproduce

1. Create environment and install dependencies:
```bash
pip install -r requirements.txt
```

2. Run pipeline scripts in order (from project root):
```bash
python src/profiling/data_profiling.py
python src/cleaning/data_cleaning.py
python src/features/target_definition.py
python src/features/feature_engineering.py
python src/validation/sanity_checks.py
python src/modeling/train_model.py
python src/scoring/risk_scoring.py
python src/marts/build_marts.py
```

3. Launch dashboard:
```bash
streamlit run dashboards/streamlit/app.py
```

---

## 11. Limitations & Future Work

- Baseline model only (no hyperparameter tuning)
- No real-time data integration
- Dashboard is analytical, not operational

Possible extensions:
- advanced models,
- scenario simulation,
- alert-based decision rules.

---

## 12. Conclusion

This project demonstrates a **complete DSS pipeline**, transforming raw supply chain data into actionable risk insights and an interactive decision support dashboard.  
The system is transparent, reproducible, and suitable for managerial decision-making contexts.

