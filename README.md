# Job Search Portal Database

Explore a synthetic recruiting dataset with 30 job postings and 35 application
records, from drafts to hiring decisions. The Streamlit app lets you search jobs, inspect applications
and run ten SQL reports against a local SQLite database.

![Browse Jobs filtered to four remote contract postings, with salaries and employers](doc/images/Browse-job.png)

## Try the demo

| In the app | What to look for in the sample data |
| --- | --- |
| **Browse Jobs** | Search for `Remote` and select `Contract` to see four postings. Set the minimum salary to `100000` to find the Full Stack Engineer role at ByteWorks LLC ($112,000). |
| **Applications Dashboard** | Select `Accepted` to see five accepted applications, including the Financial Analyst role at InvestWise Corp. |
| **Project Query Demo** | Run query 4 to find 13 jobs with no submitted applications. Query 7 shows all 30 companies, including the two with no recruiters. Expand **View SQL** to read the query behind each result. |

The pipeline contains **35 application records**. For reporting, `Not Submitted`
and `In Progress` are drafts. The other four statuses account for **28 submissions**.
Acceptance rates use all submitted records as the denominator, including those awaiting
a decision. The dashboard and query 10 show all six statuses.

[Application dashboard screenshot](doc/images/Applications-dashboard.png) ·
[Company scorecard screenshot](doc/images/Query-demo.png) ·
[Database overview screenshot](doc/images/Home.png)

## Run locally

The verified setup uses **Python 3.11**, pandas 2.2.3 and Streamlit 1.67.0.
Python includes SQLite. All sample data is in the repository.

```sh
git clone https://github.com/LucasQi/job-search-portal-database.git
cd job-search-portal-database
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` on macOS or Linux,
or `.venv\Scripts\Activate.ps1` in Windows PowerShell. Then run:

```sh
python -m pip install -r requirements.txt
python build_database.py
python -m streamlit run app.py
```

Open the local URL printed by Streamlit. The builder creates `job_portal.db`
next to the scripts. Run it again after updating the SQL files. A successful
rebuild replaces local database edits with the sample data, so copy the database
first if you want to keep your changes.

To run the checks for the database, filters and ten reports:

```sh
python -m unittest discover -s tests -v
```

For a SQL-only walkthrough, run `python build_database.py` and open
`job_portal.db` in a SQLite client. With the SQLite command-line tool installed,
`sqlite3 -header -column job_portal.db < job_portal_queries.sql` runs all ten reports
in a macOS or Linux shell.

## Database design

Each job belongs to a recruiter (`Employer`), who belongs to a company and industry.
`Applications` links candidates and jobs. Its unique candidate–job pair prevents a
second application to the same posting. `CandidateSkills` links candidates and skills
and records years of experience. `EmployeeAdmin` tracks company assignments and
supervisor relationships.

| Source | Contents |
| --- | --- |
| [Schema](job_portal_ddl.sql) | Nine tables, foreign keys, uniqueness and value constraints, and the `SubmittedApplications` reporting view |
| [Core data](job_portal_data.sql) and [additional data](extra_data.sql) | Synthetic jobs, people, companies and application histories |
| [SQL reports](job_portal_queries.sql) | Salary ranges, submission and acceptance counts, skills, company scorecards and cover-letter coverage |
| [Streamlit app](app.py) | Four read-only pages that use the same database and SQL reports |

## Project credits

This portfolio grew out of a collaborative academic project at Stony Brook University.
**Fei Qi** prepared and tested sample data, implemented and validated constraints,
built the Streamlit interface and integrated the SQL demo. **Ryan Allison** designed
the ER model and relational schema, developed the original analytical queries and
prepared query-result screenshots and presentation materials.
