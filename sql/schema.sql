-- ============================================================================
-- Loan Default Prediction & Credit Risk Scoring
-- SQL Schema: Loan Portfolio Database
-- ============================================================================
-- Designed as a normalized portfolio schema for a banking/fintech credit risk
-- team. Compatible with SQLite (used in the notebook) and easily portable to
-- PostgreSQL / SQL Server (see notes below).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- BORROWERS: one row per applicant/customer
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS borrowers (
    SK_ID_CURR              INTEGER PRIMARY KEY,
    CODE_GENDER             TEXT,
    DAYS_BIRTH              INTEGER,        -- negative days relative to application date
    NAME_EDUCATION_TYPE     TEXT,
    NAME_FAMILY_STATUS      TEXT,
    NAME_HOUSING_TYPE       TEXT,
    NAME_INCOME_TYPE        TEXT,
    OCCUPATION_TYPE         TEXT,
    CNT_CHILDREN            INTEGER,
    CNT_FAM_MEMBERS         INTEGER,
    AMT_INCOME_TOTAL        REAL,
    DAYS_EMPLOYED           INTEGER,        -- 365243 = retired/unemployed sentinel value
    REGION_RATING_CLIENT    INTEGER,        -- 1 (best) - 3 (worst) region risk rating
    EXT_SOURCE_1            REAL,           -- external bureau score, 0-1, higher = lower risk
    EXT_SOURCE_2            REAL,
    EXT_SOURCE_3            REAL
);

-- ----------------------------------------------------------------------------
-- LOANS: one row per loan/application
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS loans (
    SK_ID_PREV              INTEGER PRIMARY KEY AUTOINCREMENT,
    SK_ID_CURR              INTEGER NOT NULL REFERENCES borrowers(SK_ID_CURR),
    NAME_CONTRACT_TYPE      TEXT,           -- 'Cash loans' / 'Revolving loans'
    AMT_CREDIT               REAL,
    AMT_ANNUITY               REAL,
    AMT_GOODS_PRICE            REAL,
    FLAG_OWN_CAR             TEXT,
    FLAG_OWN_REALTY          TEXT,
    LOAN_ORIGINATION_DATE    DATE,
    TARGET                   INTEGER         -- 1 = defaulted, 0 = repaid (NULL for live/unresolved loans)
);

-- ----------------------------------------------------------------------------
-- BUREAU_HISTORY: credit bureau / prior payment behaviour per borrower
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bureau_history (
    SK_ID_CURR              INTEGER PRIMARY KEY REFERENCES borrowers(SK_ID_CURR),
    CNT_PAST_DUE_30         INTEGER DEFAULT 0,   -- count of 30+ days-past-due events
    CNT_PAST_DUE_60         INTEGER DEFAULT 0,
    CNT_PAST_DUE_90         INTEGER DEFAULT 0,
    NUM_PRIOR_LOANS         INTEGER DEFAULT 0
);

-- ----------------------------------------------------------------------------
-- SCORED_LOANS: model output, refreshed every scoring run (analytic layer)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS scored_loans (
    SK_ID_CURR              INTEGER PRIMARY KEY REFERENCES borrowers(SK_ID_CURR),
    default_probability     REAL,
    credit_score            INTEGER,
    risk_grade              TEXT,             -- A - Prime ... E - Decline
    scored_at                TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ----------------------------------------------------------------------------
-- Indexes
-- ----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_loans_borrower      ON loans(SK_ID_CURR);
CREATE INDEX IF NOT EXISTS idx_loans_origination    ON loans(LOAN_ORIGINATION_DATE);
CREATE INDEX IF NOT EXISTS idx_bureau_borrower      ON bureau_history(SK_ID_CURR);
CREATE INDEX IF NOT EXISTS idx_scored_grade         ON scored_loans(risk_grade);

-- ----------------------------------------------------------------------------
-- Notes for production deployment (Postgres / SQL Server)
-- ----------------------------------------------------------------------------
-- 1. Replace INTEGER PRIMARY KEY AUTOINCREMENT with:
--      Postgres:    SK_ID_PREV SERIAL PRIMARY KEY  (or GENERATED ALWAYS AS IDENTITY)
--      SQL Server:  SK_ID_PREV INT IDENTITY(1,1) PRIMARY KEY
-- 2. Consider partitioning `loans` by LOAN_ORIGINATION_DATE (monthly/quarterly)
--    once portfolio size grows beyond a few million rows.
-- 3. Add a `model_version` column to `scored_loans` once multiple model
--    versions are running in parallel (champion/challenger setup).
