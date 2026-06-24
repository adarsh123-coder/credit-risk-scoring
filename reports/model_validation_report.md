# Credit Risk Model Validation Report

**Model:** LightGBM Gradient Boosted Trees — Loan Default Classifier
**Generated:** 2026-06-20 00:21
**Dataset:** Synthetic data matching Home Credit schema (n=50,000)

## 1. Model Overview
- **Algorithm:** LightGBM (gradient boosted decision trees), hyperparameters tuned via Optuna (15 trials)
- **Class imbalance treatment:** Class weighting (scale_pos_weight = 9.07); SMOTE evaluated as a benchmark
- **Training samples:** 40,000 | **Test samples:** 10,000
- **Number of features:** 34

## 2. Discriminatory Power
| Metric | Value | Regulatory Benchmark | Status |
|---|---|---|---|
| AUC-ROC | 0.7872 | > 0.70 acceptable | PASS |
| Gini Coefficient | 57.44% | > 40% good | PASS |
| KS-Statistic | 44.48 | > 30 acceptable | PASS |

## 3. Population Stability
| Metric | Value | Threshold | Status |
|---|---|---|---|
| PSI (train vs. live) | 0.0236 | < 0.10 stable, < 0.25 monitor, >= 0.25 investigate | STABLE |

## 4. Top 10 Model Drivers (Mean Absolute SHAP Value)
1. EXT_SOURCE_MEAN: 0.6022
2. EXT_SOURCE_1: 0.2593
3. EXT_SOURCE_2: 0.1315
4. ANNUITY_TO_INCOME: 0.1122
5. EXT_SOURCE_3: 0.0788
6. TOTAL_PAST_DUE_EVENTS: 0.0637
7. AMT_ANNUITY: 0.0596
8. AGE_YEARS: 0.0507
9. DEBT_TO_INCOME: 0.0452
10. OCCUPATION_TYPE: 0.0349

## 5. Scorecard Summary
- Scaling: 20 points doubles the odds, base score 600 at 50:1 odds
- Risk grades and observed default rates by grade are in `data/processed/scored_loans.csv`

## 6. Explainability & Fair Lending
- SHAP (TreeExplainer) used for global and per-applicant local explanations
- Per-applicant adverse-action reason codes generated for all declined applications (see Section 8 of the notebook)
- No protected-class attributes (race, religion, etc.) used as direct model inputs

## 7. Limitations & Recommendations
- Synthetic training data used — replace with the real Home Credit dataset before any production decisioning.
- Recommend quarterly PSI monitoring and annual full model revalidation per model risk policy
- Recommend independent model validation (effective challenge) per SR 11-7 prior to deployment
