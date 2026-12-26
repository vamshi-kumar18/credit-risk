# Technical reference


```mermaid
flowchart LR
    A["Raw CSVs<br/>(application_train.csv, bureau.csv)"] -->|Chunked Load| B["PostgreSQL 16<br/>(Docker Volume)"]
    B -->|8 CTE / Window Queries| C["SQL Business Reports<br/>(data/processed/sql_results/)"]
    A -->|Feature Engineering| D["Scikit-Learn Pipeline<br/>(No Leakage, random_state=42)"]
    D -->|Stratified 70/15/15 Split| E["Model Training & Tuning<br/>(LogReg + Optuna LightGBM)"]
    E -->|Experiment Tracking| F["MLflow<br/>(mlruns/)"]
    E -->|Best Pipeline| G["models/best_model.joblib"]
    E -->|Scored Test Set| H["Power BI Export<br/>(test_scored_powerbi.csv)"]
    G -->|Inference + SHAP| I["FastAPI Service<br/>(POST /predict, GET /health)"]
```

---

## 3. Data

### Option A: Full Kaggle Dataset (Recommended for Production Benchmarks)
1. Download the **Home Credit Default Risk** dataset from Kaggle (`application_train.csv` and `bureau.csv`).
2. Place both files in `data/raw/`.

### Option B: Instant Synthetic Sample Data (Zero Setup)
If `data/raw/application_train.csv` or `data/raw/bureau.csv` is not present, `src/generate_sample_data.py` automatically generates realistic synthetic data (2,000 applicants + bureau records) so all scripts and tests run immediately out of the box.

---

## 4. Approach

1. **Database & SQL Analytics (`src/load_to_db.py`, `sql/analysis.sql`, `src/run_sql.py`):**
   - Streams CSVs in chunks into PostgreSQL 16 tables (`application_train`, `bureau`) with indexes on `SK_ID_CURR`.
   - Executes 8 business queries using CTEs, window functions (`NTILE`, `DENSE_RANK`, `RANK`, running `SUM() OVER`), and joins.
2. **Exploratory Data Analysis (`notebooks/01_eda.ipynb`):**
   - Analyzes target imbalance, missingness patterns, feature distributions, correlations, and the `DAYS_EMPLOYED == 365243` anomaly.
3. **Feature Engineering (`src/features.py`):**
   - Aggregates `bureau.csv` per `SK_ID_CURR` (active/closed/overdue loan counts, total debt, debt-to-credit ratio, prolongations).
   - Computes `CREDIT_INCOME_RATIO`, `ANNUITY_INCOME_RATIO`, `CREDIT_TERM_MONTHS`, `GOODS_TO_CREDIT_RATIO`, `EMPLOYMENT_TO_AGE_RATIO`, `EXT_SOURCE_MEAN`, and flags/replaces `DAYS_EMPLOYED == 365243`.
   - Builds an unfitted `ColumnTransformer` (`SimpleImputer` + `StandardScaler` for numerics; `SimpleImputer` + `OneHotEncoder` for categoricals) fit **only** on training data.
4. **Modeling & Tuning (`src/train.py`):**
   - Stratified 70/15/15 train/val/test split (`random_state=42`).
   - Compares class-balanced **Logistic Regression** baseline against **LightGBM** tuned via **Optuna** (10 trials in the demonstration).
   - Logs parameters, ROC-AUC, PR-AUC, recall at fixed precision, and confusion matrices to **MLflow**.
   - Saves the best pipeline to `models/best_model.joblib` and exports `data/processed/test_scored_powerbi.csv`.
5. **Explainability (`src/explain.py`):**
   - Provides `explain_applicant(pipeline, X_row, feature_names)` returning the top 5 plain-English reasons for any applicant's score.
6. **Serving (`api/main.py`):**
   - FastAPI app with `GET /health` and `POST /predict` (Pydantic-validated inputs returning `default_probability`, `risk_band` [`Low` / `Medium` / `High`], and `top_reasons`).

---

