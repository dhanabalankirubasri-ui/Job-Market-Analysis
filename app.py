import streamlit as st
import pandas as pd
import plotly.express as px
import re

# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Job Market Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================================================
# 2. PREMIUM DARK DESIGN
# ==================================================

st.markdown("""
<style>
.stApp {
    background: #0b1120;
    color: #f1f5f9;
}

[data-testid="stSidebar"] {
    background: #111827;
}

[data-testid="stMetric"] {
    background: #172235;
    border: 1px solid #293950;
    padding: 20px;
    border-radius: 14px;
}

[data-testid="stMetricLabel"] {
    color: #a5b4fc;
}

[data-testid="stMetricValue"] {
    color: #ffffff;
}

h1, h2, h3 {
    color: #e2e8f0;
}

.stTabs [data-baseweb="tab"] {
    color: #cbd5e1;
}

</style>
""", unsafe_allow_html=True)

# ==================================================
# 3. HEADER
# ==================================================

st.title("📊 JOB MARKET INTELLIGENCE")

st.caption(
    "Advanced Job Market Analysis | Recruitment Trends | Data Quality"
)

st.divider()

# ==================================================
# 4. FILE UPLOAD
# ==================================================

# ==================================================
# 4. AUTOMATIC DATASET LOADING + FILE UPLOAD
# ==================================================

DATASET_PATH = "job_postings_2026_sample.csv.csv"

uploaded_file = st.sidebar.file_uploader(
    "📂 Upload Your Own Job Dataset",
    type=["csv", "xlsx"]
)

try:
    if uploaded_file is not None:

        # Load user's uploaded dataset
        if uploaded_file.name.lower().endswith(".csv"):
            df = pd.read_csv(uploaded_file, low_memory=False)
        else:
            df = pd.read_excel(uploaded_file)

        st.success("Your uploaded dataset loaded successfully!")

    else:

        # Automatically load default GitHub dataset
        df = pd.read_csv(
            DATASET_PATH,
            low_memory=False
        )

        st.success("Default Job Market Dataset loaded automatically!")

except FileNotFoundError:
    st.error(
        "Default dataset not found. Please upload a CSV or Excel file."
    )
    st.stop()

except Exception as e:
    st.error(f"File loading error: {e}")
    st.stop()

if df.empty:
    st.error("Dataset is empty.")
    st.stop()

df.columns = df.columns.astype(str).str.strip()

st.success(
    f"Dataset loaded successfully! {len(df):,} records found."
)
# ==================================================
# 5. COLUMN DETECTION
# ==================================================

def find_column(data, aliases):

    normalized = {
        re.sub(r"[^a-z0-9]", "", str(col).lower()): col
        for col in data.columns
    }

    for alias in aliases:

        key = re.sub(
            r"[^a-z0-9]",
            "",
            alias.lower()
        )

        if key in normalized:
            return normalized[key]

    return None


job_id = find_column(df, [
    "job_id", "jobid", "posting_id",
    "post_id", "id"
])

job_title = find_column(df, [
    "job_title", "title", "job_name",
    "position", "job_position", "designation"
])

company = find_column(df, [
    "company", "company_name", "employer",
    "organization", "employer_name"
])

role_col = find_column(df, [
    "role", "job_role", "job_category", "occupation", "function"
])

country_col = find_column(df, [
    "country", "job_country", "work_country"
])

location = find_column(df, [
    "location", "city", "job_location",
    "country", "state"
])

salary = find_column(df, [
    "salary_annual_usd", "salary",
    "salary_estimate", "salary_range",
    "annual_salary", "pay"
])

skills = find_column(df, [
    "skills", "required_skills",
    "job_skills", "technical_skills"
])

experience = find_column(df, [
    "experience", "experience_level",
    "seniority", "years_experience"
])

# This dataset uses "remote" to describe work arrangement.
# It does not contain a separate employment_type column.
employment = find_column(df, [
    "remote", "work_mode",
    "work_arrangement", "remote_type",
    "employment_type", "job_type", "work_type"
])

experience_years = find_column(df, [
    "experience_years", "years_experience",
    "required_experience_years"
])

date_col = find_column(df, [
    "date_posted", "posted_date",
    "posting_date", "job_posted_date"
])


# ==================================================
# 6. DATA CLEANING
# ==================================================

clean_df = df.copy()

for col in clean_df.select_dtypes(include="object").columns:

    clean_df[col] = (
        clean_df[col]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
    )

total_rows = len(df)

missing_count = int(df.isna().sum().sum())

# ==================================================
# 7. DUPLICATE ANALYSIS
# ==================================================

if job_id:

    duplicate_id_mask = (
        df[job_id].notna()
        & df[job_id].duplicated(keep=False)
    )

    duplicate_id_records = int(duplicate_id_mask.sum())

    repeated_job_ids = int(
        df.loc[duplicate_id_mask, job_id].nunique()
    )

    duplicate_id_details = (
        df.loc[duplicate_id_mask]
        .groupby(job_id)
        .size()
        .reset_index(name="Occurrences")
        .sort_values("Occurrences", ascending=False)
    )

else:

    duplicate_id_records = 0
    repeated_job_ids = 0
    duplicate_id_details = pd.DataFrame()


if job_title:

    normalized_titles = (
        df[job_title]
        .astype("string")
        .str.strip()
        .str.lower()
    )

    title_mask = (
        normalized_titles.notna()
        & normalized_titles.duplicated(keep=False)
    )

    duplicate_title_records = int(title_mask.sum())

    repeated_titles = int(
        normalized_titles[title_mask].nunique()
    )

    duplicate_title_details = (
        normalized_titles[title_mask]
        .value_counts()
        .rename_axis("Job Title")
        .reset_index(name="Occurrences")
    )

else:

    duplicate_title_records = 0
    repeated_titles = 0
    duplicate_title_details = pd.DataFrame()


exact_duplicate_records = int(df.duplicated().sum())

# Remove exact duplicates only
clean_df = clean_df.drop_duplicates().copy()

# ==================================================
# 8. SALARY CLEANING
# ==================================================

if salary:

    # salary_annual_usd is numeric in this dataset.
    # This also supports text values containing salary ranges.
    def extract_salary(value):

        if pd.isna(value):
            return None

        try:
            return float(str(value).replace(",", "").replace("$", "").strip())
        except ValueError:
            numbers = re.findall(
                r"\d+(?:\.\d+)?",
                str(value).replace(",", "")
            )

            if not numbers:
                return None

            values = [float(x) for x in numbers]
            return sum(values) / len(values)

    clean_df["_salary_numeric"] = pd.to_numeric(
        clean_df[salary].apply(extract_salary),
        errors="coerce"
    )

# ==================================================
# 9. DATE CLEANING
# ==================================================

if date_col:

    clean_df[date_col] = pd.to_datetime(
        clean_df[date_col],
        errors="coerce"
    )

# ==================================================
# 10. INTERACTIVE FILTERS
# ==================================================

st.sidebar.divider()

st.sidebar.subheader("🎯 Interactive Dashboard Filters")

filtered_df = clean_df.copy()

if location:

    locations = sorted(
        filtered_df[location]
        .dropna()
        .astype(str)
        .unique()
    )

    selected_locations = st.sidebar.multiselect(
        "📍 Location",
        locations,
        key="location_filter"
    )

    if selected_locations:

        filtered_df = filtered_df[
            filtered_df[location]
            .astype(str)
            .isin(selected_locations)
        ]


if company:

    companies = sorted(
        filtered_df[company]
        .dropna()
        .astype(str)
        .unique()
    )

    selected_companies = st.sidebar.multiselect(
        "🏢 Company",
        companies,
        key="company_filter"
    )

    if selected_companies:

        filtered_df = filtered_df[
            filtered_df[company]
            .astype(str)
            .isin(selected_companies)
        ]


if job_title:

    titles = sorted(
        filtered_df[job_title]
        .dropna()
        .astype(str)
        .unique()
    )

    selected_titles = st.sidebar.multiselect(
        "💼 Job Title",
        titles,
        key="title_filter"
    )

    if selected_titles:

        filtered_df = filtered_df[
            filtered_df[job_title]
            .astype(str)
            .isin(selected_titles)
        ]


if experience:

    levels = sorted(
        filtered_df[experience]
        .dropna()
        .astype(str)
        .unique()
    )

    selected_levels = st.sidebar.multiselect(
        "🎓 Experience Level",
        levels,
        key="experience_filter"
    )

    if selected_levels:

        filtered_df = filtered_df[
            filtered_df[experience]
            .astype(str)
            .isin(selected_levels)
        ]


if employment:

    employment_types = sorted(
        filtered_df[employment]
        .dropna()
        .astype(str)
        .unique()
    )

    selected_employment = st.sidebar.multiselect(
        "🏠 Work Mode (Remote / On-site)",
        employment_types,
        key="employment_filter"
    )

    if selected_employment:

        filtered_df = filtered_df[
            filtered_df[employment]
            .astype(str)
            .isin(selected_employment)
        ]

st.sidebar.divider()

st.sidebar.caption(
    "Filters automatically update dashboard insights."
)

# ==================================================
# 11. KPI DASHBOARD
# ==================================================

st.subheader("📌 Key Market Indicators")

total_jobs = len(filtered_df)

total_companies = (
    filtered_df[company].nunique()
    if company else 0
)

total_locations = (
    filtered_df[location].nunique()
    if location else 0
)

avg_salary = (
    filtered_df["_salary_numeric"].mean()
    if salary else None
)

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Job Records",
    f"{total_jobs:,}"
)

c2.metric(
    "Total Companies",
    f"{total_companies:,}"
)

c3.metric(
    "Job Locations",
    f"{total_locations:,}"
)

if avg_salary is not None and pd.notna(avg_salary):

    c4.metric(
        "Average Salary",
        f"${avg_salary:,.0f}"
    )

else:

    c4.metric(
        "Average Salary",
        "N/A"
    )

st.divider()

# ==================================================
# 11A. EXECUTIVE SUMMARY
# ==================================================

st.subheader("🧠 Executive Summary")
st.caption("A quick, filter-aware snapshot of the job market in your dataset.")

summary_role_col = role_col or job_title
summary_top_role = "N/A"
summary_role_count = 0
if summary_role_col:
    role_counts = filtered_df[summary_role_col].dropna().astype(str).str.strip()
    role_counts = role_counts[role_counts != ""].value_counts()
    if not role_counts.empty:
        summary_top_role = str(role_counts.index[0]).title()
        summary_role_count = int(role_counts.iloc[0])

summary_top_country = "N/A"
summary_country_count = 0
if country_col:
    country_counts = filtered_df[country_col].dropna().astype(str).str.strip()
    country_counts = country_counts[country_counts != ""].value_counts()
    if not country_counts.empty:
        summary_top_country = str(country_counts.index[0]).upper()
        summary_country_count = int(country_counts.iloc[0])

summary_top_skill = "N/A"
summary_skill_count = 0
if skills:
    summary_skill_values = (
        filtered_df[skills].dropna().astype(str)
        .str.split(r"[,;|\n]+")
        .explode().str.strip().str.casefold()
    )
    summary_skill_values = summary_skill_values[summary_skill_values != ""]
    if not summary_skill_values.empty:
        summary_skill_counts = summary_skill_values.value_counts()
        summary_top_skill = str(summary_skill_counts.index[0]).title()
        summary_skill_count = int(summary_skill_counts.iloc[0])

summary_salary = None
if salary and "_salary_numeric" in filtered_df.columns:
    summary_salary_values = filtered_df["_salary_numeric"].dropna()
    if not summary_salary_values.empty:
        summary_salary = float(summary_salary_values.mean())

summary_remote_pct = None
if employment:
    summary_work_values = filtered_df[employment].astype("string").str.strip().str.lower()
    summary_valid_work = summary_work_values.dropna()
    if not summary_valid_work.empty:
        summary_remote_count = summary_valid_work.isin(
            ["true", "1", "yes", "remote", "fully remote"]
        ).sum()
        summary_remote_pct = float(summary_remote_count / len(summary_valid_work) * 100)

es1, es2, es3, es4 = st.columns(4)
es1.metric("Highest-Demand Role", summary_top_role, f"{summary_role_count:,} postings" if summary_role_count else None)
es2.metric("Top Hiring Country", summary_top_country, f"{summary_country_count:,} postings" if summary_country_count else None)
es3.metric("Most Demanded Skill", summary_top_skill, f"{summary_skill_count:,} postings" if summary_skill_count else None)
es4.metric("Average Annual Salary", f"${summary_salary:,.0f}" if summary_salary is not None else "N/A")

summary_notes = []
if summary_remote_pct is not None:
    summary_notes.append(f"**Remote work:** {summary_remote_pct:.1f}% of postings with a known work-mode value are classified as remote.")
if summary_top_role != "N/A":
    summary_notes.append(f"**Role demand:** {summary_top_role} is the most frequently listed role in the current selection.")
if summary_top_skill != "N/A":
    summary_notes.append(f"**Skill demand:** {summary_top_skill} appears most often in the skills data for the current selection.")
if summary_salary is not None:
    summary_notes.append(f"**Salary benchmark:** The average listed annual salary is ${summary_salary:,.0f} USD for records with salary data.")

if summary_notes:
    with st.container(border=True):
        for note in summary_notes:
            st.markdown(f"- {note}")
else:
    st.info("Not enough available columns to generate an executive summary.")

st.divider()

# ==================================================
# 12. DASHBOARD TABS
# ==================================================

overview, quality, market, skills_tab, explorer = st.tabs([
    "📈 Overview",
    "🧹 Data Quality",
    "🌍 Job Market",
    "💻 Skills Analysis",
    "📋 Data Explorer"
])

# ==================================================
# 13. OVERVIEW
# ==================================================

with overview:

    st.subheader("📈 Job Market Overview")

    col1, col2 = st.columns(2)

    if job_title:

        top_jobs = (
            filtered_df[job_title]
            .value_counts()
            .head(10)
        )

        with col1:

            fig = px.bar(
                x=top_jobs.values,
                y=top_jobs.index,
                orientation="h",
                title="Top 10 In-Demand Job Titles",
                labels={
                    "x": "Job Count",
                    "y": "Job Title"
                },
                template="plotly_dark"
            )

            fig.update_layout(
                yaxis={
                    "categoryorder": "total ascending"
                }
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    if company:

        top_companies = (
            filtered_df[company]
            .value_counts()
            .head(10)
        )

        with col2:

            fig = px.bar(
                x=top_companies.values,
                y=top_companies.index,
                orientation="h",
                title="Top 10 Hiring Companies",
                template="plotly_dark"
            )

            fig.update_layout(
                yaxis={
                    "categoryorder": "total ascending"
                }
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    if salary:

        salary_data = (
            filtered_df["_salary_numeric"]
            .dropna()
        )

        if not salary_data.empty:

            fig = px.histogram(
                x=salary_data,
                nbins=25,
                title="Salary Distribution",
                template="plotly_dark"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    if date_col:

        date_data = filtered_df.dropna(
            subset=[date_col]
        )

        if not date_data.empty:

            date_trend = (
                date_data
                .assign(Month=date_data[date_col].dt.to_period("M").astype(str))
                .groupby("Month")
                .size()
                .reset_index(name="Jobs")
            )

            fig = px.line(
                date_trend,
                x="Month",
                y="Jobs",
                markers=True,
                title="Monthly Job Posting Trend",
                template="plotly_dark"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

# ==================================================
# 14. DATA QUALITY
# ==================================================

with quality:

    st.subheader("🧹 Data Quality & Duplicate Analysis")

    q1, q2, q3, q4 = st.columns(4)

    q1.metric(
        "Missing Values",
        f"{missing_count:,}"
    )

    q2.metric(
        "Exact Duplicate Rows",
        f"{exact_duplicate_records:,}"
    )

    q3.metric(
        "Duplicate ID Records",
        f"{duplicate_id_records:,}"
    )

    q4.metric(
        "Repeated Job IDs",
        f"{repeated_job_ids:,}"
    )

    st.divider()

    st.write("### Duplicate Job ID Details")

    if job_id and duplicate_id_records > 0:

        st.dataframe(
            duplicate_id_details,
            use_container_width=True
        )

    else:

        st.success("No repeated Job IDs found.")

    st.write("### Duplicate Job Title Details")

    if job_title:

        st.metric(
            "Duplicate Job Title Records",
            f"{duplicate_title_records:,}"
        )

        st.dataframe(
            duplicate_title_details,
            use_container_width=True
        )

    st.write("### Missing Values by Column")

    missing_df = (
        df.isna()
        .sum()
        .reset_index()
    )

    missing_df.columns = [
        "Column",
        "Missing Count"
    ]

    missing_df = missing_df.sort_values(
        "Missing Count",
        ascending=False
    )

    fig = px.bar(
        missing_df,
        x="Column",
        y="Missing Count",
        title="Missing Values Analysis",
        template="plotly_dark"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==================================================
# ==================================================
#15.job market analysis
# ==================================================


# ==================================================
# 15. ADVANCED JOB MARKET INSIGHTS
# ==================================================

with market:

    st.subheader("🌍 Advanced Job Market Intelligence")

    # Detect company column
    company_col = next(
        (col for col in filtered_df.columns
         if str(col).strip().lower() in
         ["company", "company_name", "employer"]),
        None
    )

    # ---------------- TOP MARKET KPIs ----------------

    m1, m2, m3 = st.columns(3)

    if location:
        location_counts = filtered_df[location].dropna().value_counts()

        highest_location = (
            location_counts.index[0]
            if not location_counts.empty else "N/A"
        )

        highest_location_jobs = (
            location_counts.iloc[0]
            if not location_counts.empty else 0
        )

        m1.metric(
            "Top Hiring Location",
            str(highest_location),
            f"{highest_location_jobs:,} job postings"
        )

    if employment:
        employment_counts = filtered_df[employment].dropna().value_counts()

        common_employment = (
            str(employment_counts.index[0])
            if not employment_counts.empty else "N/A"
        )

        m2.metric("Most Common Work Mode", common_employment)

    if experience:
        experience_counts = filtered_df[experience].dropna().value_counts()

        common_experience = (
            str(experience_counts.index[0])
            if not experience_counts.empty else "N/A"
        )

        m3.metric("Most Required Experience", common_experience)

    st.divider()

    # ---------------- TOP HIRING COMPANIES ----------------

    st.write("### 🏢 Top 10 Hiring Companies")

    if company_col:

        company_counts = (
            filtered_df[company_col]
            .dropna()
            .astype(str)
            .str.strip()
        )

        company_counts = company_counts[
            company_counts != ""
        ].value_counts().head(10).reset_index()

        company_counts.columns = [
            "Company",
            "Job Postings"
        ]

        if not company_counts.empty:

            top_company = company_counts.iloc[0]["Company"]
            top_company_jobs = company_counts.iloc[0]["Job Postings"]

            st.metric(
                "Top Hiring Company",
                top_company,
                f"{top_company_jobs:,} job postings"
            )

            fig = px.bar(
                company_counts.sort_values("Job Postings"),
                x="Job Postings",
                y="Company",
                orientation="h",
                text="Job Postings",
                title="Companies with the Highest Job Postings",
                template="plotly_dark"
            )

            fig.update_layout(
                yaxis={"categoryorder": "total ascending"}
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("No company data available.")

    else:
        st.warning("Company column not detected.")

    st.divider()

    # ---------------- LOCATION ANALYSIS ----------------

    st.write("### 📍 Top 10 Hiring Locations")

    if location:

        location_counts = (
            filtered_df[location]
            .dropna()
            .value_counts()
            .head(10)
            .reset_index()
        )

        location_counts.columns = ["Location", "Job Postings"]

        if not location_counts.empty:

            fig = px.bar(
                location_counts,
                x="Job Postings",
                y="Location",
                orientation="h",
                text="Job Postings",
                title="Top Hiring Locations",
                template="plotly_dark"
            )

            fig.update_layout(
                yaxis={"categoryorder": "total ascending"}
            )

            st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # ---------------- WORK MODE ANALYSIS ----------------

    st.write("### 🏠 Work Mode Distribution")

    if employment:

        employment_counts = (
            filtered_df[employment]
            .dropna()
            .value_counts()
            .reset_index()
        )

        employment_counts.columns = ["Work Mode", "Job Count"]

        if not employment_counts.empty:

            fig = px.pie(
                employment_counts,
                names="Work Mode",
                values="Job Count",
                hole=0.55,
                title="Remote / On-site Work Distribution",
                template="plotly_dark"
            )

            st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # ---------------- EXPERIENCE ANALYSIS ----------------

    st.write("### 🎓 Experience Level Analysis")

    if experience:

        experience_counts = (
            filtered_df[experience]
            .dropna()
            .value_counts()
            .reset_index()
        )

        experience_counts.columns = ["Experience Level", "Job Count"]

        if not experience_counts.empty:

            fig = px.bar(
                experience_counts,
                x="Experience Level",
                y="Job Count",
                text="Job Count",
                title="Jobs by Experience Level",
                template="plotly_dark"
            )

            st.plotly_chart(fig, use_container_width=True)

    if experience_years:

        years_data = pd.to_numeric(
            filtered_df[experience_years],
            errors="coerce"
        ).dropna()

        if not years_data.empty:

            fig = px.histogram(
                x=years_data,
                nbins=15,
                title="Required Experience in Years",
                labels={
                    "x": "Experience Years",
                    "y": "Number of Job Postings"
                },
                template="plotly_dark"
            )

            st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # ---------------- SALARY ANALYSIS ----------------
    
    
# ---------------- JOB ROLE DEMAND ANALYSIS ----------------

st.divider()

st.write("### 💼 Job Role Demand Analysis")

if "role" in filtered_df.columns:

    role_counts = (
        filtered_df["role"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    role_counts = role_counts[
        role_counts != ""
    ].value_counts().head(10).reset_index()

    role_counts.columns = [
        "Job Role",
        "Job Postings"
    ]

    if not role_counts.empty:

        top_role = role_counts.iloc[0]["Job Role"]
        top_role_jobs = role_counts.iloc[0]["Job Postings"]

        st.metric(
            "Most In-Demand Job Role",
            top_role,
            f"{top_role_jobs:,} job postings"
        )

        fig = px.bar(
            role_counts.sort_values("Job Postings"),
            x="Job Postings",
            y="Job Role",
            orientation="h",
            text="Job Postings",
            title="Top 10 Most In-Demand Job Roles",
            template="plotly_dark"
        )

        fig.update_layout(
            yaxis={"categoryorder": "total ascending"}
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:
        st.info("No job role data available.")

else:
    st.warning("Role column not found.")
    
    
    
# ---------------- EDUCATION REQUIREMENTS ANALYSIS ----------------

st.divider()

st.write("### 🎓 Education Requirements Analysis")

if "education" in filtered_df.columns:

    education_counts = (
        filtered_df["education"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    education_counts = education_counts[
        education_counts != ""
    ].value_counts().reset_index()

    education_counts.columns = [
        "Education Qualification",
        "Job Postings"
    ]

    if not education_counts.empty:

        top_education = education_counts.iloc[0]["Education Qualification"]
        top_education_jobs = education_counts.iloc[0]["Job Postings"]

        st.metric(
            "Most Required Qualification",
            top_education,
            f"{top_education_jobs:,} job postings"
        )

        e1, e2 = st.columns(2)

        with e1:

            fig = px.bar(
                education_counts.head(10).sort_values("Job Postings"),
                x="Job Postings",
                y="Education Qualification",
                orientation="h",
                text="Job Postings",
                title="Jobs by Education Qualification",
                template="plotly_dark"
            )

            fig.update_layout(
                yaxis={"categoryorder": "total ascending"}
            )

            st.plotly_chart(fig, use_container_width=True)

        with e2:

            fig = px.pie(
                education_counts,
                names="Education Qualification",
                values="Job Postings",
                hole=0.55,
                title="Education Distribution",
                template="plotly_dark"
            )

            st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("No education data available.")

else:
    st.warning("Education column not found.")
    
    
    
# ---------------- SKILLS VS SALARY ANALYSIS ----------------

st.divider()

st.write("### 💻 Skills vs Salary Analysis")

if "skills" in filtered_df.columns and "_salary_numeric" in filtered_df.columns:

    skill_salary_data = []

    for _, row in filtered_df.iterrows():

        raw_skills = row["skills"]
        salary_value = row["_salary_numeric"]

        if pd.isna(raw_skills) or pd.isna(salary_value):
            continue

        # Split multiple skills
        skill_list = re.split(r"[,;|\n]+", str(raw_skills))

        # Avoid counting the same skill twice in one posting
        unique_skills = set()

        for skill in skill_list:

            skill = skill.strip().strip("[]'\" ")

            if skill and len(skill) > 1:

                skill_key = skill.casefold()

                if skill_key not in unique_skills:

                    unique_skills.add(skill_key)

                    skill_salary_data.append({
                        "Skill": skill,
                        "Skill Key": skill_key,
                        "Salary": float(salary_value)
                    })

    if skill_salary_data:

        skill_df = pd.DataFrame(skill_salary_data)

        skill_analysis = (
            skill_df.groupby("Skill Key")
            .agg(
                Skill=("Skill", "first"),
                Average_Salary=("Salary", "mean"),
                Job_Postings=("Salary", "count")
            )
            .reset_index(drop=True)
        )

        skill_analysis = skill_analysis.sort_values(
            "Job_Postings",
            ascending=False
        )

        if not skill_analysis.empty:

            # Top skill KPIs
            top_skill = skill_analysis.iloc[0]

            k1, k2, k3 = st.columns(3)

            k1.metric(
                "Most Demanded Skill",
                top_skill["Skill"]
            )

            k2.metric(
                "Job Postings",
                f"{top_skill['Job_Postings']:,}"
            )

            k3.metric(
                "Average Salary",
                f"${top_skill['Average_Salary']:,.0f}"
            )

            st.divider()

            # Top 10 skills salary comparison
            st.write("#### 💰 Average Salary by Top 10 Skills")

            top_salary_skills = (
                skill_analysis.head(10)
                .sort_values("Average_Salary")
            )

            fig = px.bar(
                top_salary_skills,
                x="Average_Salary",
                y="Skill",
                orientation="h",
                text_auto=".2s",
                title="Average Salary for In-Demand Skills",
                labels={
                    "Average_Salary": "Average Annual Salary (USD)",
                    "Skill": "Technical Skill"
                },
                template="plotly_dark"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.divider()

            # Skills demand vs salary
            st.write("#### 📈 Skill Demand vs Average Salary")

            fig = px.scatter(
                skill_analysis.head(20),
                x="Job_Postings",
                y="Average_Salary",
                size="Job_Postings",
                color="Average_Salary",
                hover_name="Skill",
                title="Relationship Between Skill Demand and Salary",
                labels={
                    "Job_Postings": "Number of Job Postings",
                    "Average_Salary": "Average Salary (USD)"
                },
                template="plotly_dark"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            # Detailed ranking table
            st.write("#### 📋 Skills Salary Ranking")

            display_skills = skill_analysis.head(15).copy()

            display_skills["Average_Salary"] = (
                display_skills["Average_Salary"].round(0)
            )

            display_skills.columns = [
                "Skill",
                "Average Salary (USD)",
                "Job Postings"
            ]

            st.dataframe(
                display_skills,
                use_container_width=True,
                hide_index=True
            )

    else:
        st.info("No valid skill and salary combinations available.")

else:
    st.warning("Skills or Salary column not detected.")
    
    
    
# ---------------- GLOBAL JOB MARKET ANALYSIS ----------------

st.divider()

st.write("### 🌎 Global Job Market Analysis")

if "country" in filtered_df.columns:

    country_data = filtered_df.copy()

    country_data["country"] = (
        country_data["country"]
        .astype("string")
        .str.strip()
    )

    country_data = country_data[
        country_data["country"].notna()
        & (country_data["country"] != "")
    ]

    if not country_data.empty:

        # Country-wise job demand
        country_counts = (
            country_data["country"]
            .value_counts()
            .head(10)
            .reset_index()
        )

        country_counts.columns = [
            "Country",
            "Job Postings"
        ]

        # Top hiring country
        top_country = country_counts.iloc[0]

        st.metric(
            "Top Hiring Country",
            top_country["Country"],
            f"{top_country['Job Postings']:,} job postings"
        )

        st.divider()

        # Top 10 countries by demand
        st.write("#### 🌍 Top 10 Countries by Job Demand")

        fig = px.bar(
            country_counts.sort_values("Job Postings"),
            x="Job Postings",
            y="Country",
            orientation="h",
            text="Job Postings",
            title="Global Job Posting Distribution",
            template="plotly_dark"
        )

        fig.update_layout(
            yaxis={"categoryorder": "total ascending"}
        )

        st.plotly_chart(fig, use_container_width=True)

        st.divider()

        # Country-wise average salary
        st.write("#### 💰 Average Salary by Country")

        if "_salary_numeric" in country_data.columns:

            country_salary = (
                country_data.dropna(
                    subset=["_salary_numeric"]
                )
                .groupby("country")["_salary_numeric"]
                .agg(["mean", "count"])
                .reset_index()
            )

            country_salary.columns = [
                "Country",
                "Average Salary",
                "Job Postings"
            ]

            # Avoid misleading averages from very small samples
            country_salary = country_salary[
                country_salary["Job Postings"] >= 5
            ]

            country_salary = (
                country_salary
                .sort_values("Average Salary", ascending=False)
                .head(10)
            )

            if not country_salary.empty:

                fig = px.bar(
                    country_salary.sort_values("Average Salary"),
                    x="Average Salary",
                    y="Country",
                    orientation="h",
                    text_auto=".2s",
                    title="Top 10 Highest-Paying Countries",
                    labels={
                        "Average Salary": "Average Annual Salary (USD)"
                    },
                    template="plotly_dark"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

            else:
                st.info("Not enough salary records for country comparison.")

    else:
        st.info("No country data available.")

else:
    st.warning("Country column not found.")
    
    
# ---------------- REMOTE JOB MARKET ANALYSIS ----------------

st.divider()

st.write("### 🏠 Remote Job Market Analysis")

if employment:

    remote_df = filtered_df.copy()

    remote_df["_work_mode"] = (
        remote_df[employment]
        .astype("string")
        .str.strip()
        .str.lower()
    )

    remote_df = remote_df[
        remote_df["_work_mode"].notna()
    ]

    if not remote_df.empty:

        # Identify remote records
        remote_mask = remote_df["_work_mode"].isin(
            ["true", "1", "yes", "remote", "fully remote"]
        )

        remote_jobs = remote_df[remote_mask]

        total_jobs = len(remote_df)
        total_remote = len(remote_jobs)

        remote_percentage = (
            total_remote / total_jobs * 100
            if total_jobs else 0
        )

        # KPI cards
        r1, r2, r3 = st.columns(3)

        r1.metric(
            "Total Remote Jobs",
            f"{total_remote:,}"
        )

        r2.metric(
            "Remote Job Percentage",
            f"{remote_percentage:.1f}%"
        )

        r3.metric(
            "Non-Remote Jobs",
            f"{total_jobs - total_remote:,}"
        )

        st.divider()

        # Remote jobs by country
        st.write("#### 🌍 Top Countries Offering Remote Jobs")

        if "country" in remote_jobs.columns:

            remote_country = (
                remote_jobs["country"]
                .dropna()
                .value_counts()
                .head(10)
                .reset_index()
            )

            remote_country.columns = [
                "Country",
                "Remote Jobs"
            ]

            if not remote_country.empty:

                fig = px.bar(
                    remote_country.sort_values("Remote Jobs"),
                    x="Remote Jobs",
                    y="Country",
                    orientation="h",
                    text="Remote Jobs",
                    title="Top 10 Countries for Remote Jobs",
                    template="plotly_dark"
                )

                fig.update_layout(
                    yaxis={"categoryorder": "total ascending"}
                )

                st.plotly_chart(fig, use_container_width=True)

        st.divider()

        # Remote opportunities by role
        st.write("#### 💼 Remote Jobs by Role")

        if "role" in remote_jobs.columns:

            remote_roles = (
                remote_jobs["role"]
                .dropna()
                .value_counts()
                .head(10)
                .reset_index()
            )

            remote_roles.columns = [
                "Job Role",
                "Remote Job Count"
            ]

            if not remote_roles.empty:

                fig = px.bar(
                    remote_roles,
                    x="Remote Job Count",
                    y="Job Role",
                    orientation="h",
                    text="Remote Job Count",
                    title="Top Remote Job Roles",
                    template="plotly_dark"
                )

                st.plotly_chart(fig, use_container_width=True)

        st.divider()

        # Remote vs non-remote salary comparison
        st.write("#### 💰 Remote vs Non-Remote Salary")

        if "_salary_numeric" in remote_df.columns:

            salary_comparison = remote_df.dropna(
                subset=["_salary_numeric"]
            ).copy()

            salary_comparison["Work Category"] = (
                remote_mask.loc[salary_comparison.index]
                .map({
                    True: "Remote",
                    False: "Non-Remote"
                })
            )

            salary_comparison = (
                salary_comparison
                .groupby("Work Category")["_salary_numeric"]
                .mean()
                .reset_index()
            )

            if not salary_comparison.empty:

                fig = px.bar(
                    salary_comparison,
                    x="Work Category",
                    y="_salary_numeric",
                    text_auto=".2s",
                    title="Average Annual Salary Comparison",
                    labels={
                        "_salary_numeric": "Average Salary (USD)"
                    },
                    template="plotly_dark"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

    else:
        st.info("No work mode data available.")

else:
    st.warning("Remote/work mode column not detected.")
    
    
    
# ---------------- JOB POSTING TRENDS ANALYSIS ----------------

st.divider()

st.write("### 📅 Job Posting Trends Analysis")

if "posted_date" in filtered_df.columns:

    trend_df = filtered_df.copy()

    trend_df["posted_date"] = pd.to_datetime(
        trend_df["posted_date"],
        errors="coerce"
    )

    trend_df = trend_df.dropna(
        subset=["posted_date"]
    )

    if not trend_df.empty:

        trend_df["Year-Month"] = (
            trend_df["posted_date"].dt.to_period("M").astype(str)
        )

        trend_df["Year"] = trend_df["posted_date"].dt.year

        # Monthly job postings
        monthly_jobs = (
            trend_df.groupby("Year-Month")
            .size()
            .reset_index(name="Job Postings")
            .sort_values("Year-Month")
        )

        # KPI
        if not monthly_jobs.empty:

            highest_month = monthly_jobs.loc[
                monthly_jobs["Job Postings"].idxmax()
            ]

            t1, t2, t3 = st.columns(3)

            t1.metric(
                "Total Months Analyzed",
                len(monthly_jobs)
            )

            t2.metric(
                "Highest Hiring Month",
                highest_month["Year-Month"]
            )

            t3.metric(
                "Jobs in Peak Month",
                f"{highest_month['Job Postings']:,}"
            )

            st.divider()

            # Monthly trend
            st.write("#### 📈 Monthly Job Posting Trend")

            fig = px.line(
                monthly_jobs,
                x="Year-Month",
                y="Job Postings",
                markers=True,
                title="Monthly Job Market Demand",
                template="plotly_dark"
            )

            fig.update_layout(
                xaxis_title="Month",
                yaxis_title="Number of Job Postings"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.divider()

            # Year-wise job postings
            st.write("#### 📊 Year-wise Job Posting Analysis")

            yearly_jobs = (
                trend_df.groupby("Year")
                .size()
                .reset_index(name="Job Postings")
            )

            fig = px.bar(
                yearly_jobs,
                x="Year",
                y="Job Postings",
                text="Job Postings",
                title="Job Postings by Year",
                template="plotly_dark"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    else:
        st.info("No valid posting dates available.")

else:
    st.warning("Posted date column not found.")
    
    
    
# ---------------- BUSINESS INSIGHTS & RECOMMENDATIONS ----------------

st.divider()

st.write("### 🧠 Business Insights & Recommendations")

insights = []

# Top hiring location
if location:
    loc_counts = filtered_df[location].dropna().value_counts()

    if not loc_counts.empty:
        insights.append(
            f"📍 **Highest Job Demand:** {loc_counts.index[0]} "
            f"has {loc_counts.iloc[0]:,} job postings."
        )

# Top hiring company
if company:
    comp_counts = filtered_df[company].dropna().value_counts()

    if not comp_counts.empty:
        insights.append(
            f"🏢 **Leading Hiring Company:** {comp_counts.index[0]} "
            f"has {comp_counts.iloc[0]:,} job postings."
        )

# Most common experience
if experience:
    exp_counts = filtered_df[experience].dropna().value_counts()

    if not exp_counts.empty:
        insights.append(
            f"🎓 **Most Required Experience Level:** "
            f"{exp_counts.index[0]} is the most frequently requested."
        )

# Average salary
if salary:
    salary_values = filtered_df["_salary_numeric"].dropna()

    if not salary_values.empty:
        insights.append(
            f"💰 **Average Annual Salary:** "
            f"${salary_values.mean():,.0f} USD."
        )

# Top skill
if "skills" in filtered_df.columns:

    all_skills = (
        filtered_df["skills"]
        .dropna()
        .astype(str)
        .str.split(r"[,;|\n]+")
        .explode()
        .str.strip()
    )

    all_skills = all_skills[all_skills != ""]

    if not all_skills.empty:
        skill_counts = all_skills.str.casefold().value_counts()

        insights.append(
            f"💻 **Most Demanded Skill:** "
            f"{skill_counts.index[0]} appears most frequently in job postings."
        )

# Remote percentage
if employment:

    work_values = (
        filtered_df[employment]
        .astype("string")
        .str.strip()
        .str.lower()
    )

    valid_work = work_values.dropna()

    if not valid_work.empty:

        remote_count = valid_work.isin(
            ["true", "1", "yes", "remote", "fully remote"]
        ).sum()

        remote_pct = remote_count / len(valid_work) * 100

        insights.append(
            f"🏠 **Remote Opportunities:** "
            f"{remote_pct:.1f}% of classified job postings are remote."
        )

# Display insights
if insights:

    for insight in insights:
        st.markdown(f"- {insight}")

else:
    st.info("Not enough data to generate business insights.")

st.divider()

st.write("### 🚀 Career Recommendations")

st.success(
    "Focus on developing in-demand technical skills such as Python, "
    "SQL, Excel and Power BI. Strengthen practical experience through "
    "projects and build a portfolio based on real-world job market data."
)

st.info(
    "Use the dashboard filters to compare locations, experience levels, "
    "companies and salary trends before making career decisions."
)








    
# ---------------- SALARY ANALYSIS ----------------

st.write("### 💰 Salary Insights")

if salary:

    salary_data = filtered_df["_salary_numeric"].dropna()

    if not salary_data.empty:

        # Salary KPIs
        s1, s2, s3 = st.columns(3)

        s1.metric("Minimum Salary", f"${salary_data.min():,.0f}")
        s2.metric("Average Salary", f"${salary_data.mean():,.0f}")
        s3.metric("Maximum Salary", f"${salary_data.max():,.0f}")

        st.divider()

        # Annual Salary Distribution
        st.write("#### 📊 Annual Salary Distribution")

        fig = px.histogram(
            x=salary_data,
            nbins=30,
            title="Annual Salary Distribution",
            labels={
                "x": "Annual Salary (USD)",
                "y": "Job Count"
            },
            template="plotly_dark"
        )

        st.plotly_chart(fig, use_container_width=True)

        st.divider()

        # Salary vs Experience Level
        st.write("#### 🎓 Average Salary by Experience Level")

        if experience:

            exp_salary = filtered_df[
                [experience, "_salary_numeric"]
            ].dropna()

            exp_salary = (
                exp_salary.groupby(experience)["_salary_numeric"]
                .mean()
                .reset_index()
            )

            exp_salary.columns = [
                "Experience Level",
                "Average Salary"
            ]

            if not exp_salary.empty:

                fig = px.bar(
                    exp_salary,
                    x="Experience Level",
                    y="Average Salary",
                    text_auto=".2s",
                    title="Average Annual Salary by Experience Level",
                    labels={
                        "Average Salary": "Average Salary (USD)"
                    },
                    template="plotly_dark"
                )

                st.plotly_chart(fig, use_container_width=True)

        # Salary vs Numeric Experience
        if experience_years:

            st.write("#### 📈 Salary vs Years of Experience")

            scatter_data = filtered_df[
                [experience_years, "_salary_numeric"]
            ].copy()

            scatter_data[experience_years] = pd.to_numeric(
                scatter_data[experience_years],
                errors="coerce"
            )

            scatter_data = scatter_data.dropna()

            if not scatter_data.empty:

                fig = px.scatter(
                    scatter_data,
                    x=experience_years,
                    y="_salary_numeric",
                    opacity=0.5,
                    title="Relationship Between Experience and Salary",
                    labels={
                        experience_years: "Years of Experience",
                        "_salary_numeric": "Annual Salary (USD)"
                    },
                    template="plotly_dark"
                )

                st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("No valid salary values available.")

else:
    st.warning("Salary column not detected.")


# ==================================================
# 16. ADVANCED SKILLS ANALYSIS
# ==================================================

with skills_tab:

    st.subheader("💻 Advanced Skills Intelligence")

    if skills:

        # Extract skills from each job posting
        skill_data = filtered_df[[skills]].copy().reset_index(drop=True)

        skill_data["_job_row"] = range(len(skill_data))

        skill_data["Skill"] = (
            skill_data[skills]
            .fillna("")
            .astype(str)
            .str.lower()
            .str.split(r"[,;|\n]")
        )

        skill_data = skill_data.explode("Skill")

        skill_data["Skill"] = (
            skill_data["Skill"].str.strip()
        )

        skill_data = skill_data[
            skill_data["Skill"] != ""
        ]

        # Count each skill only once per job posting
        skill_data = skill_data.drop_duplicates(
            subset=["_job_row", "Skill"]
        )

        skill_counts = (
            skill_data["Skill"]
            .value_counts()
            .head(10)
        )

        if not skill_counts.empty:

            # Skill percentage
            skill_percentage = (
                skill_counts / max(len(filtered_df), 1)
            ) * 100

            # Most demanded skill
            most_demanded_skill = skill_counts.index[0]

            most_demanded_count = skill_counts.iloc[0]

            most_demanded_percentage = (
                skill_percentage.iloc[0]
            )

            # KPI cards
            k1, k2, k3 = st.columns(3)

            k1.metric(
                "Most Demanded Skill",
                most_demanded_skill.title()
            )

            k2.metric(
                "Job Postings Requiring It",
                f"{most_demanded_count:,}"
            )

            k3.metric(
                "Skill Demand Percentage",
                f"{most_demanded_percentage:.2f}%"
            )

            st.divider()

            # Top 10 skills chart
            st.write("### 🏆 Top 10 In-Demand Skills")

            chart_df = pd.DataFrame({
                "Skill": skill_counts.index.str.title(),
                "Job Postings": skill_counts.values
            })

            fig = px.bar(
                chart_df,
                x="Job Postings",
                y="Skill",
                orientation="h",
                text="Job Postings",
                title="Top 10 Most Demanded Skills",
                template="plotly_dark"
            )

            fig.update_layout(
                yaxis={
                    "categoryorder": "total ascending"
                }
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.divider()

            # Skill percentage chart
            st.write("### 📊 Skill Demand Percentage")

            percentage_df = pd.DataFrame({
                "Skill": skill_counts.index.str.title(),
                "Percentage": skill_percentage.values
            })

            fig = px.bar(
                percentage_df,
                x="Skill",
                y="Percentage",
                text="Percentage",
                title="Percentage of Job Postings Requiring Each Skill",
                template="plotly_dark"
            )

            fig.update_traces(
                texttemplate="%{text:.2f}%",
                textposition="outside"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.divider()

            # Ranking table
            st.write("### 🥇 Skills Ranking")

            ranking_df = pd.DataFrame({
                "Rank": range(1, len(skill_counts) + 1),
                "Skill": skill_counts.index.str.title(),
                "Job Postings": skill_counts.values,
                "Demand Percentage": [
                    f"{x:.2f}%"
                    for x in skill_percentage.values
                ]
            })

            st.dataframe(
                ranking_df,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No skill values available.")

    else:

        st.warning(
            "Skills column not detected in your dataset."
        )


# ==================================================
# 17. DATA EXPLORER
# ==================================================

with explorer:

    st.subheader("📋 Explore Job Dataset")

    search = st.text_input(
        "🔎 Search jobs, companies, locations or keywords"
    )

    display_df = filtered_df.copy()

    if search:

        mask = display_df.astype(str).apply(
            lambda col: col.str.contains(
                search,
                case=False,
                na=False,
                regex=False
            )
        ).any(axis=1)

        display_df = display_df[mask]

    st.write(
        f"Showing {len(display_df):,} records"
    )

    st.dataframe(
        display_df,
        use_container_width=True,
        height=450
    )

    csv_data = display_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "⬇️ Download Filtered Data",
        data=csv_data,
        file_name="job_market_analysis.csv",
        mime="text/csv"
    )

# ==================================================
# 18. FOOTER
# ==================================================

st.divider()

st.caption(
    "JOB MARKET INTELLIGENCE | "
    "Python • Pandas • Plotly • Streamlit"
)

