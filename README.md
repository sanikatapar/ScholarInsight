# ScholarInsight
**National Scholarship Monitoring & Indian Education Analytics Platform**

ScholarInsight is a full-stack Data Science, Machine Learning, and Policy Decision-Support platform built on verified Indian official education and demographic datasets.

---

## 1. Objectives & Problem Statement

India's school infrastructure, higher education enrolment, literacy rates, and employment outcomes vary sharply across states and districts. ScholarInsight transforms multi-source government datasets into unified exploratory analytics, statistical hypothesis tests, reproducible ML predictions, central scholarship eligibility checks, and what-if budget simulations under unified Role-Based Access Control (Analyst & Admin).

---

## 2. System Architecture & Technology Stack

### Backend
- **Framework**: FastAPI (`backend/app/main.py`) with SPA fallback routing
- **Database & ORM**: SQLAlchemy 2.0 (`SQLite` at `data/scholarinsight.db`, configurable via `DATABASE_URL`)
- **Data Science & ML**: Pandas, NumPy, SciPy, Scikit-learn (`Pipeline` with `SimpleImputer` + `StandardScaler` + estimator), Joblib
- **Reports & Exports**: OpenPyXL (`.xlsx` multi-sheet workbook), ReportLab (`.pdf` executive report), CSV exports
- **Security**: PBKDF2-HMAC-SHA256 salted password hashing, PyJWT (`HS256`), OAuth2 Bearer authentication, and backend RBAC (`require_role(["Admin"])`)

### Frontend
- **Framework**: React 18, TypeScript, Vite (`frontend/`)
- **Styling**: Tailwind CSS — clean light theme (white surfaces, `#F8FAFC` canvas, `#0F2942` deep navy, `#2563EB` blue primary accent, `#0D9488` teal indicators)
- **Visualizations**: Plotly.js (`react-plotly.js`) with 594-district GeoJSON Choropleth maps, Histograms + KDE, Box Plots, Scatter + OLS & Residual Plots, Correlation Heatmaps, Scree & K-Means Projections

---

## 3. Verified Official Datasets & Registry

ScholarInsight maintains datasets separately by reporting period and geographic granularity so historical baselines are never mixed with current records as though they represent the same year:

| Dataset | Source | Reporting Period | Coverage | Geographic Level |
| :--- | :--- | :--- | :--- | :--- |
| **UDISE+ School Education** | DoSEL, Ministry of Education | 2023–24 to 2025–26 | 784 districts, 36 States/UTs | District (2025–26) & State (2023–26) |
| **AISHE Final Report** | Dept. of Higher Education, MoE | 2023–24 | All India + 36 States/UTs | State / UT |
| **PLFS Annual Report** | NSO / MoSPI | Jan–Dec 2025 | 111 literacy rows; 3,330 employment rows | State / UT × Sector × Gender |
| **Population Projections** | National Commission on Population, MoHFW | 2011–2036 | 37 rows (2026 projected context) | State / UT |
| **U-DISE 2015–16 & Census PCA 2011** | DoSEL / Census of India | 2011 / 2015–16 (Historical Baseline) | 680 districts / 640 census districts | Pre-reorganization District |
| **Central Scholarship Schemes** | National Scholarship Portal (NSP), AICTE, UGC | Academic Year 2024–25 | 8 verified central schemes | National / Regional (NER) |

---

## 4. Data Preprocessing & ETL Methodology

The ETL engine (`backend/app/services/etl_pipeline.py`) supports any registered CSV/Excel or database table without mutating source archives:
1. Exact duplicate detection and removal.
2. Invalid-value sanitization (infinite value handling, out-of-range percentage clamping).
3. Configurable missing-value imputation (`median`, `mean`, `mode`).
4. Outlier detection and clipping (`IQR × 1.5` or `Z-score`).
5. Categorical encoding (`frequency` or `label` encoding on suffix columns).
6. Feature scaling (`StandardScaler`, `MinMaxScaler`, `RobustScaler`).
7. Reproducible before/after profiling (`rows_before`, `rows_after`, operations log) and cleaned CSV generation in `data/processed/cleaned_*.csv`.

---

## 5. Statistical & Exploratory Analysis

- **Descriptive Metrics**: Mean, 95% t-Confidence Interval of the Mean, Median, Mode, Variance (ddof=1), Sample Standard Deviation, Min, Max, Q1, Q3, IQR, Skewness, Kurtosis.
- **EDA & Bivariate**: Histogram + Gaussian KDE, Five-Number Summary Box Plots, Missing-Value Completeness Profile, Pearson Correlation Heatmap, Scatter Plot with Sample Covariance and statistically gated OLS trendline (`p < 0.05` & `|r| ≥ 0.20`).
- **Hypothesis Testing**: Welch's Two-Sample `t`-Test, One-Way ANOVA, and Pearson Chi-Square Test of Independence with stated null/alternative hypotheses and significance conclusions (`p < alpha`).

---

## 6. Machine Learning Methodology & Primary Model Results

All supervised models are trained inside an end-to-end `sklearn.pipeline.Pipeline` (`SimpleImputer(strategy='median')` → `StandardScaler()` → estimator) with fixed `random_state=42`, 5-fold cross-validation strictly inside `X_train`, portable project-relative storage under `data/models/*.joblib`, training-range out-of-distribution checks during inference, and strict target-leakage exclusion.

### Primary Supervised Model: Secondary School Dropout Rate Estimation
- **Dataset**: UDISE+ 2025–26 District Dataset (`N = 784` districts; 80/20 split -> `627` train / `157` test, `1` missing feature value median-imputed inside CV pipeline)
- **Target Variable**: `dropout_secondary_pct` (Secondary school dropout %)
- **Algorithm**: `RandomForestRegressor` (`n_estimators = 100`)
- **Features (12 non-leaking inputs)**: `electricity_pct`, `drinking_water_pct`, `girls_toilet_pct`, `computer_pct`, `internet_pct`, `overall_ptr`, `transition_middle_to_sec_pct`, `govt_enrolment_pct`, `pvt_enrolment_pct`, `library_pct`, `playground_pct`, `smart_classroom_func_pct`
- **Observed Held-Out Test & CV Evaluation (`random_state=42`)**:
  - **Test R²**: `0.4207` (Train R²: `0.9120`)
  - **MAE**: `3.2410` percentage points
  - **MSE**: `23.5513`
  - **RMSE**: `4.8530` percentage points
  - **5-Fold CV R²**: `0.3689` (±`0.0657`)
- **Other Supported Techniques**: Classification (`RandomForest`, `LogisticRegression`, `DecisionTree`, `KNN` on `is_digital_priority` / `is_high_need` explicitly marked as formula-derived proxies), Regression (`Ridge`, `LinearRegression`, `DecisionTree`), `KMeans` clustering (`k=2..8`), `PCA`, and `IsolationForest` (`contamination=0.04`) outlier detection.

---

## 7. Scholarship Eligibility & Policy Funding Simulation

- **Eligibility Checker**: Evaluates family income ceilings, academic score cutoffs, social/disability categories, gender rules, education levels, NER domicile restrictions (`UGC-ISHAN-UDAY`), and dynamic database `EligibilityRule` rows. Displays source guidelines, academic year, and an explicit notice that official NSP/AICTE/UGC authorities determine final approval.
- **Funding Simulator**: Interactive what-if budget modeling accepting Available Budget (`₹ Crores`), Assumed Grant per Student (`₹`), Income Ceiling, Merit Cutoff, and Target Take-Up Rate to compute estimated eligible beneficiaries, funded capacity, remaining budget, or uncovered demand (explicitly labelled as demographic proxy simulations).

---

## 8. User Roles (Unified Dashboard RBAC)

- **Analyst**: Overview dashboard, Explore Data, Statistical Analysis & EDA, ML Studio & Predictions, Scholarship Eligibility & Funding Simulation, Reports & Data Exports.
- **Admin**: All Analyst capabilities plus Dataset Management (CSV/Excel validation, upload, versioned replacement, deletion, ETL preprocessing), User Management (create accounts, assign roles, activate/deactivate), and System Monitoring & Settings.

---

## 9. Installation, Running & Testing

### Environment Setup (`.env`)
Copy `.env.example` to `.env` and configure `SECRET_KEY` and optional `DATABASE_URL` / `ALLOWED_ORIGINS`.

### Backend Setup & Run
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
python run.py
```

### Frontend Build
```bash
npm --prefix frontend install
npm --prefix frontend run build
```
When `frontend/dist` is built, `http://127.0.0.1:8000` serves both the SPA and `/api/*` endpoints (with interactive OpenAPI docs at `http://127.0.0.1:8000/docs`).

### Automated Tests
```bash
.venv/bin/python -m pytest -p no:asyncio backend/tests/test_backend.py -v
```

---

## 10. Known Limitations

- District-level Census PCA (2011) and legacy U-DISE (2015–16) cover 680 pre-reorganization districts, whereas UDISE+ 2025–26 covers 784 districts; the two vintages are deliberately analyzed separately rather than merged.
- Funding Simulator beneficiary estimates rely on demographic proxies derived from Census population and household income estimates rather than live Ministry DBT beneficiary disbursement logs.
- ML feature importance and Pearson correlation metrics quantify statistical predictive importance / linear association only and do not imply causal proof.
- Scholarship eligibility checks are advisory pre-screenings; official scheme portals handle submission and verification.
