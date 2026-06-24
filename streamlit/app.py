"""
Loan Default Prediction & Credit Risk Scoring — Streamlit App
================================================================
Run with:  streamlit run app.py

Two modes:
  1. Portfolio Dashboard — browse/filter the already-scored loan portfolio
  2. Score a New Applicant — enter applicant details, get a live PD, credit
     score, risk grade, and SHAP-based explanation

Expects the artifacts produced by the notebook:
  data/processed/lightgbm_credit_model.txt
  data/processed/scored_loans.csv
  data/raw/application_train.csv
Run the notebook first if these don't exist yet.
"""

import os
import numpy as np
import pandas as pd
import streamlit as st
import lightgbm as lgb
import shap
import matplotlib.pyplot as plt

st.set_page_config(page_title="Credit Risk Scoring", page_icon="\U0001F3E6", layout="wide")

DATA_DIR = "data"
MODEL_PATH = f"{DATA_DIR}/processed/lightgbm_credit_model.txt"
SCORED_PATH = f"{DATA_DIR}/processed/scored_loans.csv"
RAW_PATH = f"{DATA_DIR}/raw/application_train.csv"

CATEGORICAL_FEATURES = [
    "NAME_CONTRACT_TYPE", "CODE_GENDER", "FLAG_OWN_CAR", "FLAG_OWN_REALTY",
    "NAME_INCOME_TYPE", "NAME_EDUCATION_TYPE", "NAME_FAMILY_STATUS", "NAME_HOUSING_TYPE",
    "OCCUPATION_TYPE",
]


@st.cache_resource
def load_model():
    if not os.path.exists(MODEL_PATH):
        return None
    return lgb.Booster(model_file=MODEL_PATH)


@st.cache_data
def load_scored_portfolio():
    if not os.path.exists(SCORED_PATH):
        return None
    return pd.read_csv(SCORED_PATH)


@st.cache_data
def load_raw_for_options():
    if not os.path.exists(RAW_PATH):
        return None
    return pd.read_csv(RAW_PATH)


def engineer_features(row: dict) -> pd.DataFrame:
    """Mirrors the notebook's feature engineering for a single applicant dict."""
    df = pd.DataFrame([row])

    df["AGE_YEARS"] = df["AGE_YEARS_INPUT"]
    df["DAYS_BIRTH"] = -(df["AGE_YEARS"] * 365.25).astype(int)
    df["EMPLOYED_YEARS"] = df["EMPLOYED_YEARS_INPUT"]
    df["DAYS_EMPLOYED"] = np.where(
        df["NAME_INCOME_TYPE"].isin(["Pensioner", "Unemployed", "Student"]),
        365243, -(df["EMPLOYED_YEARS"] * 365.25).astype(int)
    )
    df["IS_RETIRED_OR_UNEMPLOYED"] = (df["DAYS_EMPLOYED"] == 365243).astype(int)

    df["DEBT_TO_INCOME"] = df["AMT_CREDIT"] / df["AMT_INCOME_TOTAL"]
    df["ANNUITY_TO_INCOME"] = df["AMT_ANNUITY"] / (df["AMT_INCOME_TOTAL"] / 12)
    df["CREDIT_TO_GOODS_RATIO"] = df["AMT_CREDIT"] / df["AMT_GOODS_PRICE"]
    df["INCOME_PER_FAMILY_MEMBER"] = df["AMT_INCOME_TOTAL"] / df["CNT_FAM_MEMBERS"].clip(lower=1)

    df["TOTAL_PAST_DUE_EVENTS"] = df["CNT_PAST_DUE_30"] + df["CNT_PAST_DUE_60"] + df["CNT_PAST_DUE_90"]
    df["SEVERE_DELINQUENCY_FLAG"] = (df["CNT_PAST_DUE_90"] > 0).astype(int)
    df["PRIOR_LOANS_PER_YEAR"] = df["NUM_PRIOR_LOANS"] / df["EMPLOYED_YEARS"].clip(lower=1)
    df["EXT_SOURCE_MEAN"] = df[["EXT_SOURCE_1", "EXT_SOURCE_2", "EXT_SOURCE_3"]].mean(axis=1)

    for c in CATEGORICAL_FEATURES:
        df[c] = df[c].astype("category")

    return df


def risk_grade(score):
    if score >= 700: return "A - Prime"
    elif score >= 650: return "B - Near-Prime"
    elif score >= 600: return "C - Subprime"
    elif score >= 550: return "D - High Risk"
    else: return "E - Decline"


PDO, BASE_SCORE, BASE_ODDS = 20, 600, 50
FACTOR = PDO / np.log(2)
OFFSET = BASE_SCORE - FACTOR * np.log(BASE_ODDS)


def proba_to_score(p_default):
    p_default = np.clip(p_default, 1e-6, 1 - 1e-6)
    odds_good = (1 - p_default) / p_default
    return OFFSET + FACTOR * np.log(odds_good)


st.title("\U0001F3E6 Loan Default Prediction & Credit Risk Scoring")
st.caption("Banking / FinTech \u00b7 LightGBM \u00b7 SHAP \u00b7 Built from the companion Jupyter notebook")

model = load_model()
scored_df = load_scored_portfolio()
raw_df = load_raw_for_options()

if model is None:
    st.warning(
        "No trained model found at `data/processed/lightgbm_credit_model.txt`. "
        "Run the notebook (`credit_risk_scoring.ipynb`) first, then restart this app."
    )
    st.stop()

tab1, tab2 = st.tabs(["\U0001F4CA Portfolio Dashboard", "\U0001F4DD Score a New Applicant"])

# ---------------------------------------------------------------------------
# TAB 1: PORTFOLIO DASHBOARD
# ---------------------------------------------------------------------------
with tab1:
    if scored_df is None:
        st.info("No scored portfolio found yet — run the notebook's scorecard section first.")
    else:
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Loans", f"{len(scored_df):,}")
        col2.metric("Portfolio Default Rate", f"{scored_df['actual_default'].mean()*100:.2f}%")
        col3.metric("Avg Credit Score", f"{scored_df['credit_score'].mean():.0f}")
        col4.metric("High-Risk Loans (D/E)", f"{(scored_df['risk_grade'].isin(['D - High Risk','E - Decline'])).sum():,}")

        st.divider()

        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Default rate by risk grade")
            grade_summary = scored_df.groupby("risk_grade").agg(
                n_loans=("SK_ID_CURR", "count"),
                observed_default_rate=("actual_default", "mean"),
            ).reset_index().sort_values("risk_grade")
            grade_summary["observed_default_rate"] *= 100
            st.bar_chart(grade_summary.set_index("risk_grade")["observed_default_rate"])

        with c2:
            st.subheader("Credit score distribution")
            fig, ax = plt.subplots()
            ax.hist(scored_df.loc[scored_df.actual_default == 0, "credit_score"], bins=30, alpha=0.6, label="Repaid")
            ax.hist(scored_df.loc[scored_df.actual_default == 1, "credit_score"], bins=30, alpha=0.6, label="Defaulted")
            ax.set_xlabel("Credit score")
            ax.legend()
            st.pyplot(fig)

        st.subheader("Highest-risk loans (review queue)")
        st.dataframe(
            scored_df.sort_values("default_probability", ascending=False).head(25),
            use_container_width=True,
        )

# ---------------------------------------------------------------------------
# TAB 2: SCORE A NEW APPLICANT
# ---------------------------------------------------------------------------
with tab2:
    st.subheader("Enter applicant details")

    def opts(col, default_list):
        if raw_df is not None and col in raw_df.columns:
            return sorted(raw_df[col].dropna().unique().tolist())
        return default_list

    with st.form("score_form"):
        c1, c2, c3 = st.columns(3)
        with c1:
            contract_type = st.selectbox("Contract type", opts("NAME_CONTRACT_TYPE", ["Cash loans", "Revolving loans"]))
            gender = st.selectbox("Gender", opts("CODE_GENDER", ["M", "F"]))
            own_car = st.selectbox("Owns a car?", ["Y", "N"])
            own_realty = st.selectbox("Owns realty?", ["Y", "N"])
            income_type = st.selectbox("Income type", opts("NAME_INCOME_TYPE", ["Working", "Commercial associate", "Pensioner"]))
            education = st.selectbox("Education", opts("NAME_EDUCATION_TYPE", ["Secondary / secondary special", "Higher education"]))
        with c2:
            family_status = st.selectbox("Family status", opts("NAME_FAMILY_STATUS", ["Married", "Single / not married"]))
            housing_type = st.selectbox("Housing type", opts("NAME_HOUSING_TYPE", ["House / apartment", "Rented apartment"]))
            occupation = st.selectbox("Occupation", opts("OCCUPATION_TYPE", ["Laborers", "Sales staff", "Managers"]))
            age_years = st.slider("Age (years)", 18, 75, 38)
            employed_years = st.slider("Years employed", 0, 45, 5)
            children = st.number_input("Number of children", 0, 10, 0)
        with c3:
            family_members = st.number_input("Family members", 1, 10, 2)
            income = st.number_input("Annual income", 25_000, 5_000_000, 180_000, step=5000)
            credit_amt = st.number_input("Loan/credit amount", 45_000, 4_050_000, 500_000, step=5000)
            annuity = st.number_input("Monthly annuity", 1_000, 300_000, 25_000, step=500)
            goods_price = st.number_input("Goods price", 45_000, 4_050_000, 480_000, step=5000)

        st.markdown("**Bureau & credit-bureau scores**")
        c4, c5, c6 = st.columns(3)
        with c4:
            ext1 = st.slider("EXT_SOURCE_1 (bureau score 1)", 0.0, 1.0, 0.5)
            ext2 = st.slider("EXT_SOURCE_2 (bureau score 2)", 0.0, 1.0, 0.5)
        with c5:
            ext3 = st.slider("EXT_SOURCE_3 (bureau score 3)", 0.0, 1.0, 0.5)
            region_rating = st.selectbox("Region rating", [1, 2, 3], index=1)
        with c6:
            past_due_30 = st.number_input("30+ day past-due events", 0, 20, 0)
            past_due_60 = st.number_input("60+ day past-due events", 0, 20, 0)
            past_due_90 = st.number_input("90+ day past-due events", 0, 20, 0)
        prior_loans = st.number_input("Number of prior loans", 0, 50, 2)

        submitted = st.form_submit_button("Score this applicant", type="primary")

    if submitted:
        applicant = {
            "NAME_CONTRACT_TYPE": contract_type, "CODE_GENDER": gender,
            "FLAG_OWN_CAR": own_car, "FLAG_OWN_REALTY": own_realty,
            "NAME_INCOME_TYPE": income_type, "NAME_EDUCATION_TYPE": education,
            "NAME_FAMILY_STATUS": family_status, "NAME_HOUSING_TYPE": housing_type,
            "OCCUPATION_TYPE": occupation, "CNT_CHILDREN": children,
            "CNT_FAM_MEMBERS": family_members, "AMT_INCOME_TOTAL": income,
            "AMT_CREDIT": credit_amt, "AMT_ANNUITY": annuity, "AMT_GOODS_PRICE": goods_price,
            "EXT_SOURCE_1": ext1, "EXT_SOURCE_2": ext2, "EXT_SOURCE_3": ext3,
            "REGION_RATING_CLIENT": region_rating,
            "CNT_PAST_DUE_30": past_due_30, "CNT_PAST_DUE_60": past_due_60, "CNT_PAST_DUE_90": past_due_90,
            "NUM_PRIOR_LOANS": prior_loans,
            "AGE_YEARS_INPUT": age_years, "EMPLOYED_YEARS_INPUT": employed_years,
        }
        X_new = engineer_features(applicant)

        numeric_features = [
            "CNT_CHILDREN", "AMT_INCOME_TOTAL", "AMT_CREDIT", "AMT_ANNUITY", "AMT_GOODS_PRICE",
            "CNT_FAM_MEMBERS", "EXT_SOURCE_1", "EXT_SOURCE_2", "EXT_SOURCE_3", "REGION_RATING_CLIENT",
            "CNT_PAST_DUE_30", "CNT_PAST_DUE_60", "CNT_PAST_DUE_90", "NUM_PRIOR_LOANS",
            "AGE_YEARS", "EMPLOYED_YEARS", "IS_RETIRED_OR_UNEMPLOYED", "DEBT_TO_INCOME",
            "ANNUITY_TO_INCOME", "CREDIT_TO_GOODS_RATIO", "INCOME_PER_FAMILY_MEMBER",
            "TOTAL_PAST_DUE_EVENTS", "SEVERE_DELINQUENCY_FLAG", "PRIOR_LOANS_PER_YEAR", "EXT_SOURCE_MEAN",
        ]
        model_input = X_new[CATEGORICAL_FEATURES + numeric_features]

        pd_default = model.predict(model_input)[0]
        score = proba_to_score(np.array([pd_default]))[0]
        grade = risk_grade(score)

        st.divider()
        r1, r2, r3 = st.columns(3)
        r1.metric("Default Probability", f"{pd_default*100:.1f}%")
        r2.metric("Credit Score", f"{score:.0f}")
        r3.metric("Risk Grade", grade)

        if grade in ["D - High Risk", "E - Decline"]:
            st.error(f"Decision guidance: **Decline or refer to manual underwriting** (Grade {grade}).")
        elif grade == "C - Subprime":
            st.warning(f"Decision guidance: **Approve with risk-based pricing** (Grade {grade}).")
        else:
            st.success(f"Decision guidance: **Approve at standard terms** (Grade {grade}).")

        st.subheader("Why this score? (SHAP explanation)")
        explainer = shap.TreeExplainer(model)
        shap_vals = explainer.shap_values(model_input)
        contrib = pd.Series(shap_vals[0], index=model_input.columns).sort_values(key=abs, ascending=False).head(8)
        st.bar_chart(contrib)
        st.caption("Positive values increase predicted default risk; negative values decrease it.")
