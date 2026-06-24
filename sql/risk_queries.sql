-- ============================================================================
-- Loan Default Prediction & Credit Risk Scoring
-- Risk Analyst Query Library
-- ============================================================================
-- Run against the loan_portfolio.db (SQLite) built in the notebook, or port to
-- Postgres/SQL Server using the schema in schema.sql.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Portfolio composition: loan count, volume, and default rate by segment
-- ----------------------------------------------------------------------------
SELECT
    b.NAME_INCOME_TYPE,
    COUNT(*)                          AS n_loans,
    ROUND(SUM(l.AMT_CREDIT), 0)       AS total_credit_volume,
    ROUND(AVG(l.AMT_CREDIT), 0)       AS avg_credit_amt,
    ROUND(AVG(l.TARGET) * 100, 2)     AS default_rate_pct
FROM loans l
JOIN borrowers b ON b.SK_ID_CURR = l.SK_ID_CURR
GROUP BY b.NAME_INCOME_TYPE
ORDER BY default_rate_pct DESC;

-- ----------------------------------------------------------------------------
-- 2. Vintage analysis: default rate by loan origination quarter
-- ----------------------------------------------------------------------------
SELECT
    strftime('%Y', LOAN_ORIGINATION_DATE) || '-Q' ||
        ((CAST(strftime('%m', LOAN_ORIGINATION_DATE) AS INTEGER) - 1) / 3 + 1) AS vintage_quarter,
    COUNT(*)                      AS n_loans,
    ROUND(AVG(TARGET) * 100, 2)   AS default_rate_pct
FROM loans
GROUP BY vintage_quarter
ORDER BY vintage_quarter;

-- ----------------------------------------------------------------------------
-- 3. High-risk cohort for underwriting / collections review
--    (severe delinquency history OR weak bureau score)
-- ----------------------------------------------------------------------------
SELECT
    l.SK_ID_CURR,
    b.NAME_INCOME_TYPE,
    b.AMT_INCOME_TOTAL,
    l.AMT_CREDIT,
    ROUND(l.AMT_CREDIT * 1.0 / b.AMT_INCOME_TOTAL, 2) AS credit_to_income,
    bh.CNT_PAST_DUE_60,
    bh.CNT_PAST_DUE_90,
    b.EXT_SOURCE_2,
    l.TARGET
FROM loans l
JOIN borrowers b ON b.SK_ID_CURR = l.SK_ID_CURR
JOIN bureau_history bh ON bh.SK_ID_CURR = l.SK_ID_CURR
WHERE bh.CNT_PAST_DUE_90 > 0
   OR b.EXT_SOURCE_2 < 0.2
ORDER BY bh.CNT_PAST_DUE_90 DESC, b.EXT_SOURCE_2 ASC;

-- ----------------------------------------------------------------------------
-- 4. Default rate by risk grade (post-scoring, joins scored_loans)
-- ----------------------------------------------------------------------------
SELECT
    s.risk_grade,
    COUNT(*)                        AS n_loans,
    ROUND(AVG(s.credit_score), 0)   AS avg_credit_score,
    ROUND(AVG(l.TARGET) * 100, 2)   AS observed_default_rate_pct
FROM scored_loans s
JOIN loans l ON l.SK_ID_CURR = s.SK_ID_CURR
GROUP BY s.risk_grade
ORDER BY avg_credit_score DESC;

-- ----------------------------------------------------------------------------
-- 5. Concentration risk: top regions/segments by exposure
-- ----------------------------------------------------------------------------
SELECT
    b.REGION_RATING_CLIENT,
    COUNT(*)                       AS n_loans,
    ROUND(SUM(l.AMT_CREDIT), 0)    AS total_exposure,
    ROUND(AVG(l.TARGET) * 100, 2)  AS default_rate_pct
FROM loans l
JOIN borrowers b ON b.SK_ID_CURR = l.SK_ID_CURR
GROUP BY b.REGION_RATING_CLIENT
ORDER BY total_exposure DESC;

-- ----------------------------------------------------------------------------
-- 6. Debt-to-income outliers: applicants borrowing far beyond typical multiples
-- ----------------------------------------------------------------------------
SELECT
    l.SK_ID_CURR,
    b.AMT_INCOME_TOTAL,
    l.AMT_CREDIT,
    ROUND(l.AMT_CREDIT * 1.0 / b.AMT_INCOME_TOTAL, 2) AS debt_to_income,
    l.TARGET
FROM loans l
JOIN borrowers b ON b.SK_ID_CURR = l.SK_ID_CURR
WHERE (l.AMT_CREDIT * 1.0 / b.AMT_INCOME_TOTAL) > 10
ORDER BY debt_to_income DESC
LIMIT 50;

-- ----------------------------------------------------------------------------
-- 7. Month-over-month new originations and rolling default rate
--    (for the Power BI trend page)
-- ----------------------------------------------------------------------------
SELECT
    strftime('%Y-%m', LOAN_ORIGINATION_DATE) AS origination_month,
    COUNT(*)                                 AS n_loans,
    ROUND(SUM(AMT_CREDIT), 0)                AS total_originated,
    ROUND(AVG(TARGET) * 100, 2)              AS default_rate_pct
FROM loans
GROUP BY origination_month
ORDER BY origination_month;
