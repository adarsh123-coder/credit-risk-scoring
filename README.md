# Loan Default Prediction & Credit Risk Scoring

**#ML-04 | Banking / FinTech | Intermediate**
Python · LightGBM · Scikit-learn · imbalanced-learn · SHAP · SQL · Power BI · Streamlit · Optuna

Banks lose billions to bad loans. This project builds a full credit risk scoring pipeline — from
raw application data to a regulator-ready model with SHAP explanations — covering everything in
the workflow below.

## Problem Statement
Credit scoring models predict the probability a borrower will default, enabling smarter lending
decisions and regulatory compliance (Basel III). This project builds a full credit risk model
with SHAP explanations for regulatory audits.

## What's in this folder

```
credit_risk_project/
├── credit_risk_scoring.ipynb   ← MAIN NOTEBOOK — run this first (Restart & Run All)
├── data/
│   ├── raw/application_train.csv      ← synthetic Home-Credit-schema data (swap for real Kaggle data)
│   └── processed/                     ← model file, scored loans, SQLite portfolio DB
├── sql/
│   ├── schema.sql                     ← normalized loan portfolio database schema
│   └── risk_queries.sql               ← production-ready risk analyst queries
├── streamlit/
│   └── app.py                         ← interactive scoring dashboard (run: streamlit run app.py)
├── powerbi/
│   ├── dashboard_outline.md           ← page-by-page Power BI build spec + DAX measures
│   └── powerbi_export.csv             ← flat, dashboard-ready data extract
└── reports/
    └── model_validation_report.md     ← auto-generated regulatory model validation report
```

## End-to-End Workflow
| # | Step |
|---|---|
| 01 | Load Home Credit-schema dataset (synthetic, or your real Kaggle CSV) |
| 02 | SQL: design loan portfolio database |
| 03 | EDA: default rates by segment, vintage analysis |
| 04 | Feature engineering: debt-to-income, payment history |
| 05 | SMOTE + class weight balancing |
| 06 | Train LightGBM credit score model (Optuna-tuned) |
| 07 | Build scorecard with points allocation (PDO scaling) |
| 08 | SHAP for model explainability (regulatory requirement) |
| 09 | KS-statistic, Gini, PSI model evaluation |
| 10 | Power BI credit risk dashboard |
| 11 | Regulatory model validation report |

## Getting Started

1. **Run the notebook**: `jupyter notebook credit_risk_scoring.ipynb` → Restart & Run All.
   It generates the synthetic dataset, builds the SQLite portfolio DB, trains the model, builds
   the scorecard, runs SHAP, computes KS/Gini/PSI, and writes the validation report — all
   artifacts land in `data/processed/` and `reports/`.

2. **Swap in real data** (recommended next step): download `application_train.csv` from Kaggle's
   [Home Credit Default Risk](https://www.kaggle.com/c/home-credit-default-risk) competition and
   place it at `data/raw/application_train.csv`. Re-run the notebook — nothing else changes,
   since the synthetic data matches the same column schema.

3. **Launch the Streamlit app**:
   ```bash
   cd streamlit
   pip install streamlit lightgbm shap pandas numpy matplotlib
   streamlit run app.py
   ```
   Browse the scored portfolio or score a brand-new applicant live with a SHAP explanation.

4. **Build the Power BI dashboard**: open `powerbi/powerbi_export.csv` in Power BI Desktop and
   follow the page-by-page spec in `powerbi/dashboard_outline.md`.

5. **Query the portfolio database directly**: open `data/processed/loan_portfolio.db` in any
   SQLite client (e.g. DB Browser for SQLite) and run the queries in `sql/risk_queries.sql`.

## Key Results (on synthetic data — re-run on real data for production numbers)
See `reports/model_validation_report.md` for the live numbers from your last run, including
AUC-ROC, Gini coefficient, KS-statistic, and PSI against the standard regulatory benchmarks.

## Notes
- The synthetic dataset is generated with realistic correlations (bureau scores, debt-to-income,
  delinquency history all drive default risk the way they do in real Home Credit data) so every
  technique in the notebook is meaningfully exercised even before you plug in real data.
- Class imbalance is handled two ways for comparison: class weighting (the production-recommended
  approach for credit risk) and SMOTE (shown as a benchmark).
- The scorecard uses standard Points-to-Double-the-Odds (PDO) scaling, the same approach used in
  FICO-style scorecards.

## Author
Adarsh Bind
