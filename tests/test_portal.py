import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import chdir, closing
from pathlib import Path

from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]


class PortalTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / "portal"
        self.root.mkdir()
        for source in [*ROOT.glob("*.py"), *ROOT.glob("*.sql")]:
            shutil.copy(source, self.root)
        self.db = self.root / "job_portal.db"
        self.build()

    def build(self, cwd=None, check=True):
        return subprocess.run(
            [sys.executable, str(self.root / "build_database.py")],
            cwd=cwd or self.root, capture_output=True, text=True, check=check,
        )

    def app(self, page):
        app = AppTest.from_file(str(self.root / "app.py"), default_timeout=15).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.radio), 1, "The portal should open its navigation")
        return app.radio[0].set_value(page).run()

    def test_builder_uses_project_paths(self):
        result = self.build(cwd=self.root.parent, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.root.parent / self.db.name).exists())

    def test_failed_rebuild_preserves_existing_database(self):
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("INSERT INTO Skill (Name) VALUES ('Local addition')")
            db.commit()
        original = self.db.read_bytes()
        with (self.root / "extra_data.sql").open("a") as sql:
            sql.write("\nINSERT INTO MissingTable VALUES (1);\n")
        result = self.build(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.db.read_bytes(), original)

    def test_seed_job_employers_match_applications(self):
        with closing(sqlite3.connect(self.db)) as db:
            rows = db.execute("""
                SELECT Title, CompanyName FROM Job
                JOIN Employer USING (EmployerID) JOIN Company USING (CompanyID)
                WHERE Title IN ('Financial Analyst', 'Frontend Developer', 'Full Stack Engineer')
            """)
            self.assertEqual(dict(rows), {
                "Financial Analyst": "InvestWise Corp", "Frontend Developer": "ByteWorks LLC",
                "Full Stack Engineer": "ByteWorks LLC",
            })
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))

    def test_salary_and_experience_constraints(self):
        with closing(sqlite3.connect(self.db)) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE Job SET Salary = 'unlisted' WHERE JobID = 1")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE CandidateSkills SET ExperienceYears = 2.5 WHERE CandidateID = 1")

    def test_queries_run_through_the_app(self):
        with chdir(self.root):
            app = self.app("Project Query Demo")
            options = app.selectbox[0].options
            self.assertEqual(len(options), 10)
            results = []
            for title in options:
                app.selectbox[0].set_value(title).run()
                app.button[0].click().run()
                self.assertFalse(app.error)
                self.assertFalse(app.exception)
                results.append(app.dataframe[0].value)
        candidates, companies, pipeline = results[1], results[6], results[9]
        self.assertIn("Hannah Ward", candidates["CandidateName"].to_list())  # draft only
        self.assertEqual(len(companies), 30)
        self.assertEqual(companies["NumApplicationsReceived"].sum(), 28)
        self.assertEqual(len(pipeline), 35)
        self.assertEqual(len(results[3]), 13)  # jobs with no submissions
        finance = results[4].set_index("CompanyName").loc["InvestWise Corp"]
        self.assertEqual((finance.TotalApplications, finance.Accepted, finance.AcceptanceRatePct),
                         (4, 2, 50.0))
        self.assertEqual(len(results[5]), 30)  # includes skills with zero candidates
        self.assertEqual(results[7]["WithCoverLetter"].sum() + results[7]["WithoutCoverLetter"].sum(), 28)

    def test_blank_cover_letter_matches_dashboard_and_report(self):
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("UPDATE Applications SET CoverLetter = char(9,10,13) WHERE ApplicationID = 1")
            db.commit()
        with chdir(self.root):
            app = self.app("Applications Dashboard")
            dashboard = app.dataframe[0].value.set_index("ApplicationID")
            self.assertEqual(dashboard.loc[1, "HasCoverLetter"], "No")
            app.radio[0].set_value("Project Query Demo").run()
            app.selectbox[0].set_value(app.selectbox[0].options[7]).run()
            app.button[0].click().run()
            job = app.dataframe[0].value.set_index("Title").loc["Software Engineer"]
            self.assertEqual((job.WithCoverLetter, job.WithoutCoverLetter), (0, 2))

    def test_query_picker_preserves_semicolons_in_sql(self):
        (self.root / "job_portal_queries.sql").write_text(
            "-- 1. Work arrangement; benefits\nSELECT 'Hybrid; remote' AS Arrangement;",
            encoding="utf-8",
        )
        with chdir(self.root):
            app = self.app("Project Query Demo")
            self.assertEqual(app.selectbox[0].options, ["1. Work arrangement; benefits"])
            app.button[0].click().run()
            self.assertEqual(app.dataframe[0].value["Arrangement"].to_list(), ["Hybrid; remote"])

    def test_search_handles_unlisted_salary_and_literal_keywords(self):
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("""INSERT INTO Job (EmployerID, Title, JobType, Location)
                          VALUES (1, '100% Remote Analyst', 'Contract', 'Remote')""")
            db.commit()
        with chdir(self.root):
            app = self.app("Browse Jobs")
            self.assertEqual(len(app.dataframe[0].value), 31)
            app.text_input[0].set_value("%").run()
            self.assertEqual(app.dataframe[0].value["Title"].to_list(), ["100% Remote Analyst"])
            app.number_input[0].set_value(50000).run()
            self.assertTrue(app.dataframe[0].value.empty)

    def test_app_opens_from_another_directory_and_filters_status(self):
        with chdir(self.root.parent):
            app = self.app("Applications Dashboard")
            app.selectbox[0].set_value("Accepted").run()
            self.assertEqual(app.dataframe[0].value["Status"].to_list(), ["Accepted"] * 5)


if __name__ == "__main__":
    unittest.main()
