# Power BI Credit Risk Dashboard — Build Spec

**Data source:** `powerbi_export.csv` (10,000 scored loans, 35 columns — one flat table joining
scored_loans, loans, borrowers, and bureau_history from the SQL portfolio database). Refresh this
file by re-running the notebook's export cell, or point Power BI directly at `loan_portfolio.db`
via an ODBC/SQLite connector for a live connection.

Import into Power BI Desktop: **Get Data → Text/CSV → powerbi_export.csv**. Set data types:
`LOAN_ORIGINATION_DATE` → Date, `default_probability` → Decimal, `credit_score` → Whole Number,
`risk_grade` / `NAME_*` columns → Text.

---

## Suggested measures (DAX)

```dax
Total Loans = COUNTROWS(powerbi_export)

Default Rate = DIVIDE(SUM(powerbi_export[TARGET]), [Total Loans])

Total Exposure = SUM(powerbi_export[AMT_CREDIT])

Avg Credit Score = AVERAGE(powerbi_export[credit_score])

High Risk Loan Count = CALCULATE([Total Loans], powerbi_export[risk_grade] IN {"D - High Risk", "E - Decline"})

PD-weighted Expected Loss = SUMX(powerbi_export, powerbi_export[default_probability] * powerbi_export[AMT_CREDIT] * 0.45)
-- 0.45 is a placeholder Loss Given Default (LGD) assumption; replace with the bank's actual LGD model output.
```

---

## Page 1 — Portfolio Overview
- **KPI cards:** Total Loans, Total Exposure, Portfolio Default Rate, Avg Credit Score
- **Bar chart:** Loan count by `risk_grade` (A–E), colored by grade (green → red)
- **Line chart:** Monthly originations and default rate, dual axis, by `origination_month`
- **Donut chart:** Loan mix by `NAME_CONTRACT_TYPE`
- **Slicers:** Date range (`LOAN_ORIGINATION_DATE`), `NAME_INCOME_TYPE`, `risk_grade`

## Page 2 — Risk Segmentation
- **Matrix/table:** Default rate by `NAME_INCOME_TYPE` × `NAME_EDUCATION_TYPE`
- **Scatter plot:** `debt_to_income` (x) vs `default_probability` (y), bubble size = `AMT_CREDIT`,
  colored by `risk_grade` — flags concentration of risky, large loans
- **Bar chart:** Default rate by `age_years` bucket (use a calculated column to bin into 18-25,
  26-35, 36-45, 46-55, 56-65, 65+)
- **Bar chart:** Default rate by `REGION_RATING_CLIENT`

## Page 3 — Scorecard & Model Performance
- **Histogram:** `credit_score` distribution, split by `TARGET` (overlaid)
- **Table:** Risk grade summary — n_loans, avg_score, observed default rate (mirrors the
  `grade_summary` table from the notebook)
- **Gauge/KPI:** Latest KS-statistic, Gini coefficient, PSI (manually update from
  `reports/model_validation_report.md` after each model refresh, or wire up a small Python/R
  visual to recompute live)

## Page 4 — Bureau & Delinquency
- **Bar chart:** Default rate by `CNT_PAST_DUE_90` (0 vs 1+ vs 2+)
- **Table:** Top 50 highest debt-to-income, highest-risk applicants (mirrors SQL query #6 in
  `sql/risk_queries.sql`) for underwriting/collections drill-down
- **Card:** % of portfolio with any 90+ day delinquency history

---

## Suggested filters/bookmarks
- **Bookmark "Underwriting View":** filtered to `risk_grade` D/E, sorted by `default_probability` desc
- **Bookmark "Executive View":** Page 1 only, last 12 months

## Refresh cadence
Recommend scheduled refresh aligned with the notebook's scoring cadence (e.g. monthly batch
scoring) — point Power BI Service's scheduled refresh at the same `data/processed/` export path
or the underlying database once this moves to a production warehouse.
