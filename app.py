import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "job_portal.db"
QUERY_FILE = ROOT / "job_portal_queries.sql"


def get_connection():
    return sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)


def run_query(sql, params=()):
    with closing(get_connection()) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def load_project_queries():
    if not QUERY_FILE.exists():
        return {}

    text = QUERY_FILE.read_text(encoding="utf-8")
    queries = {}
    start = 0
    for end in re.finditer(r";|\Z", text):
        statement = text[start:end.end()].strip()
        if end.group() and not sqlite3.complete_statement(statement):
            continue  # A semicolon inside a string or comment is part of the SQL.
        start = end.end()
        title = f"Query {len(queries) + 1}"
        if statement.startswith("--"):
            header, _, statement = statement.partition("\n")
            title = header[2:].strip()
        if statement.strip():
            queries[title] = statement.strip()
    return queries


st.set_page_config(page_title="Job Search Portal", layout="wide")

st.title("Job Search Portal")

if not DB_PATH.exists():
    st.info("Build the sample database from the project directory, then refresh this page.")
    st.code("python build_database.py", language="bash")
    st.stop()


menu = st.sidebar.radio(
    "Navigation",
    [
        "Home",
        "Browse Jobs",
        "Applications Dashboard",
        "Project Query Demo",
    ],
)


if menu == "Home":
    st.header("Database Overview")

    counts_query = """
    SELECT 'Industry' AS TableName, COUNT(*) AS RowCount FROM Industry
    UNION ALL
    SELECT 'Company', COUNT(*) FROM Company
    UNION ALL
    SELECT 'EmployeeAdmin', COUNT(*) FROM EmployeeAdmin
    UNION ALL
    SELECT 'Employer', COUNT(*) FROM Employer
    UNION ALL
    SELECT 'Job', COUNT(*) FROM Job
    UNION ALL
    SELECT 'Candidate', COUNT(*) FROM Candidate
    UNION ALL
    SELECT 'Skill', COUNT(*) FROM Skill
    UNION ALL
    SELECT 'CandidateSkills', COUNT(*) FROM CandidateSkills
    UNION ALL
    SELECT 'Applications', COUNT(*) FROM Applications;
    """

    st.dataframe(
        run_query(counts_query), width="stretch", hide_index=True,
        column_config={"TableName": "Table", "RowCount": "Records"},
    )


elif menu == "Browse Jobs":
    st.header("Browse and Search Jobs")

    search, salary, kind = st.columns([2, 1, 1])
    keyword = search.text_input("Job title, company, or location")

    min_salary = salary.number_input(
        "Minimum salary ($)",
        help="A minimum of zero also includes jobs with no listed salary.",
        min_value=0,
        value=0,
        step=5000,
    )

    job_types_df = run_query("""
        SELECT DISTINCT JobType
        FROM Job
        ORDER BY JobType;
    """)

    job_types = ["All"] + job_types_df["JobType"].tolist()

    selected_type = kind.selectbox("Job type", job_types)

    sql = """
    SELECT
        j.Title, co.CompanyName, j.Location, j.Salary, j.JobType, i.IndustryName,
        j.PostedDate, e.FirstName || ' ' || e.LastName AS EmployerContact, j.JobID
    FROM Job j
    INNER JOIN Employer e
        ON j.EmployerID = e.EmployerID
    INNER JOIN Company co
        ON e.CompanyID = co.CompanyID
    INNER JOIN Industry i
        ON co.IndustryID = i.IndustryID
    WHERE (? = 0 OR j.Salary >= ?)
    """

    params = [min_salary, min_salary]

    keyword = keyword.strip()
    if keyword:
        sql += """
        AND (
            instr(lower(j.Title), lower(?)) > 0
            OR instr(lower(co.CompanyName), lower(?)) > 0
            OR instr(lower(j.Location), lower(?)) > 0
        )
        """
        params.extend([keyword] * 3)

    if selected_type != "All":
        sql += " AND j.JobType = ?"
        params.append(selected_type)

    sql += " ORDER BY j.Salary DESC, j.JobID;"

    jobs_df = run_query(sql, params)

    st.caption(f"{len(jobs_df)} matching jobs" if len(jobs_df) != 1 else "1 matching job")
    st.dataframe(
        jobs_df, width="stretch", hide_index=True,
        column_config={"CompanyName": "Company", "Salary": st.column_config.NumberColumn(format="dollar"),
                       "JobType": "Job type", "IndustryName": "Industry", "PostedDate": "Posted",
                       "EmployerContact": "Recruiter", "JobID": "Job ID"},
    )

elif menu == "Applications Dashboard":
    st.header("Applications Dashboard")
    st.caption("Includes drafts and submitted applications.")

    status_options_df = run_query("""
        SELECT DISTINCT Status
        FROM Applications
        ORDER BY Status;
    """)

    status_options = ["All"] + status_options_df["Status"].tolist()

    selected_status = st.selectbox("Filter by application status", status_options)

    sql = """
    SELECT
        a.ApplicationID,
        c.FirstName || ' ' || c.LastName AS CandidateName,
        c.Qualification,
        j.Title AS JobTitle,
        co.CompanyName,
        j.Salary,
        a.Status,
        a.AppliedAt,
        CASE
            WHEN NULLIF(TRIM(a.CoverLetter, char(9,10,11,12,13,32,160)), '') IS NULL THEN 'No'
            ELSE 'Yes'
        END AS HasCoverLetter
    FROM Applications a
    INNER JOIN Candidate c
        ON a.CandidateID = c.CandidateID
    INNER JOIN Job j
        ON a.JobID = j.JobID
    INNER JOIN Employer e
        ON j.EmployerID = e.EmployerID
    INNER JOIN Company co
        ON e.CompanyID = co.CompanyID
    """

    params = []

    if selected_status != "All":
        sql += " WHERE a.Status = ?"
        params.append(selected_status)

    sql += " ORDER BY a.AppliedAt DESC, a.ApplicationID;"

    applications_df = run_query(sql, params)

    st.caption(f"{len(applications_df)} application records")
    st.dataframe(
        applications_df, width="stretch", hide_index=True,
        column_config={"Salary": st.column_config.NumberColumn(format="dollar"),
                       "CandidateName": "Candidate", "JobTitle": "Job", "CompanyName": "Company",
                       "AppliedAt": "Recorded", "HasCoverLetter": "Cover letter", "ApplicationID": "ID"},
    )


elif menu == "Project Query Demo":
    st.header("Project Query Demo")

    if run_query("SELECT name FROM sqlite_master WHERE type='view' AND name='SubmittedApplications'").empty:
        st.warning("These reports need the updated schema. Back up any local edits, "
                   "then run python build_database.py from the project directory.")
        st.stop()

    project_queries = load_project_queries()

    if not project_queries:
        st.warning("Could not find or load job_portal_queries.sql.")
    else:
        query_name = st.selectbox(
            "Choose a project query",
            list(project_queries.keys())
        )

        sql = project_queries[query_name]

        with st.expander("View SQL"):
            st.code(sql, language="sql")

        if st.button("Run Query"):
            try:
                result = run_query(sql)
                st.subheader("Query Result")
                st.dataframe(result, width="stretch", hide_index=True)
                st.caption(f"{len(result)} rows returned.")
            except Exception as error:
                st.error(f"Query failed: {error}")
