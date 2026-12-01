# app/app.py: "Where do you stand?" tool
# Purpose: load data, fit Model 1 (same as 02_analysis 3e), let the user pick inputs

import pandas as pd                        # data tables
import statsmodels.api as sm               # model families (Binomial)
import statsmodels.formula.api as smf      # formula-style models (smf.glm)
import streamlit as st                     # Streamlit, nicknamed st

st.title("AI-Native or Left Behind?")  # big heading
st.write("Where do you stand? This tool is under construction.")  # intro text

@st.cache_data  # read the CSV only once
def load_data():
    df = pd.read_csv("data/processed/clean.csv")  # path from the project folder
    return df

@st.cache_resource  # fit the model only once, then reuse it
def fit_model1():
    df = load_data()
    model_vars = ["ai_work", "age_group", "college", "job_broad",
                  "gender", "income_reg", "race", "weight"]
    dm = df[model_vars].copy()                               # same 8 columns as 02_analysis
    dm["job_broad"] = dm["job_broad"].fillna("No job group")  # same as 02_analysis
    dm = dm.dropna()                                         # 1103 -> 1102 rows

    m1 = smf.glm(
        "ai_work ~ C(age_group, Treatment('18-29'))"
        " + C(college)"
        " + C(job_broad, Treatment('Office/knowledge'))"
        " + C(gender) + C(income_reg) + C(race)",
        data=dm,
        family=sm.families.Binomial(),
        var_weights=dm["weight"],
    ).fit(cov_type="HC1")
    return m1, dm  # hand back the model AND the data it used

m1, dm = fit_model1()  # run it (only fits on the first load)

# --- Inputs: what the user picks (labels copied exactly from clean.csv) ---
age = st.selectbox(
    "Your age group",
    ["18-29", "30-44", "45-59", "60+"],
)
degree = st.selectbox(
    "Do you have a bachelor's degree or higher?",
    ["Yes", "No"],
)
job = st.selectbox(
    "Your type of job",
    ["Office/knowledge", "Care & education", "Frontline", "Other / not sure"],
    help="Office/knowledge: management, business, finance, tech, engineering, "
         "science, legal, arts & media, office/admin support. "
         "Care & education: healthcare (doctors, nurses, technicians, aides), "
         "teaching, community & social services. "
         "Frontline: sales, food service, cleaning, personal care, police & fire, "
         "farming, construction, repair, production, transportation.",
)

college = (degree == "Yes")  # turn "Yes"/"No" into True/False to match the data

# TEMPORARY: check the model matches the notebook
st.write("You picked:", age, college, job)
st.write("Model rows:", int(m1.nobs), "| Intercept:", round(m1.params["Intercept"], 4))