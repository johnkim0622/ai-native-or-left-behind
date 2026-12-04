# app/app.py: "Where do you stand?" tool
# Purpose: predict a user's chance of using AI at work from Model 1 (02_analysis 3e)

import numpy as np                         # weighted averages
import pandas as pd                        # data tables
import statsmodels.api as sm               # model families (Binomial)
import statsmodels.formula.api as smf      # formula-style models (smf.glm)
import streamlit as st                     # Streamlit, nicknamed st

st.title("AI-Native or Left Behind?")  # big heading
st.write(
    "Pick your age, degree and job type to see your predicted chance of using AI at work, "
    "based on a July 2026 survey of 1,103 employed U.S. adults (Epoch AI / Ipsos)."
)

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

JOBS = ["Office/knowledge", "Care & education", "Frontline"]  # the 3 real job groups

def avg_pred(changes):
    """Set the given columns to new values for EVERYONE, then return the weighted average prediction (%)."""
    if changes.get("job_broad") == "Other / not sure":                           # decision C
        known = dm[dm["job_broad"].isin(JOBS)]                                   # people in the 3 real groups
        shares = known.groupby("job_broad")["weight"].sum() / known["weight"].sum()  # each group's weighted share
        return sum(shares[g] * avg_pred({**changes, "job_broad": g}) for g in JOBS)  # blend the 3 predictions
    alt = dm.copy()                       # copy so the real data is never changed
    for col, val in changes.items():      # e.g. col = "age_group", val = "60+"
        alt[col] = val                    # everyone now has that value
    p = m1.predict(alt)                   # each person's predicted chance (0 to 1)
    return 100 * np.average(p, weights=dm["weight"])  # weighted average, as a %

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

# --- Results ---
overall = avg_pred({})  # no changes = the real weighted average (about 42.9%)
pred = avg_pred({"age_group": age, "college": college, "job_broad": job})  # the user's %

st.metric(
    "Your predicted chance of using AI at work",
    f"{pred:.1f}%",
    delta=f"{pred - overall:+.1f} points vs. the average worker ({overall:.1f}%)",
)

# --- Why: each pick on its own, vs. the average (decision B) ---
effects = {
    f"Job type ({job})": avg_pred({"job_broad": job}) - overall,
    f"Degree ({degree})": avg_pred({"college": college}) - overall,
    f"Age ({age})": avg_pred({"age_group": age}) - overall,
}
biggest = max(effects, key=lambda name: abs(effects[name]))  # the pick with the largest effect, + or -

st.subheader("What drives your number")
for name, val in effects.items():
    line = f"{name}: {val:+.1f} points"
    if name == biggest:
        line = f"**{line}** (biggest factor)"
    st.markdown("- " + line)
st.caption("Each pick is shown on its own, compared with the average worker, "
           "so the three don't add up exactly to your total.")

# --- Context from Q2 (same for everyone) ---
st.subheader("If you do use AI at work")
st.write(
    "Among AI users who compared their tasks before and after AI (n = 284), "
    "about 2 in 5 saved time overall (40.5%), 2 in 5 saw no change (40.6%), "
    "and 1 in 5 got slower (18.9%). This split was about the same for every "
    "age, degree and job group."
)

# --- Fine print ---
st.caption(
    "Estimates from a weighted logistic regression (Model 1). Gender, income and race "
    "are averaged over. These describe groups of workers, not you personally. "
    "Code and full analysis: github.com/johnkim0622/ai-native-or-left-behind"
)