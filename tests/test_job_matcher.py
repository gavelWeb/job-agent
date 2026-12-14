import tempfile
import unittest
from pathlib import Path
from app.database import init_db, connect
from app.job_matcher import match_job, run_matching


class TestProfileMatching(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.db = root / "test.db"
        self.profile = root / "profile.yaml"
        init_db(self.db)
        self.profile.write_text("""profile:
  target_roles: [DevOps Engineer, Linux Administrator]
  skills: [Linux, Docker, Kubernetes, Python]
  languages:
    English: C1
    French: Beginner
  employment:
    types: [full_time, contract]
  experience_years: 8
""", encoding="utf-8")
        with connect(self.db) as conn:
            conn.execute("""CREATE TABLE parser_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT, job_id INTEGER NOT NULL,
                model TEXT, status TEXT, facts_count INTEGER, error TEXT,
                created_at TEXT, parser_version TEXT)""")
            conn.execute("""CREATE TABLE job_facts (
                id INTEGER PRIMARY KEY AUTOINCREMENT, job_id INTEGER NOT NULL,
                category TEXT NOT NULL, value TEXT NOT NULL, normalized_value TEXT,
                importance TEXT NOT NULL DEFAULT 'unspecified', evidence TEXT NOT NULL DEFAULT '',
                extraction_method TEXT NOT NULL DEFAULT 'ai', confidence REAL NOT NULL DEFAULT 1.0,
                created_at TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL DEFAULT '')""")
            conn.execute("""INSERT INTO jobs (
                source, external_id, title, description, contract_type, working_hours,
                created_at, updated_at
            ) VALUES ('jobs.lu', '1', 'DevOps Engineer', 'Description',
                      'Permanent', 'Full time', 'today', 'today')""")
            conn.execute("""INSERT INTO parser_runs (job_id, status, parser_version)
                VALUES (1, 'success', 'job-facts-v4-llama32-q6k')""")
            for category, value, importance in (
                ("technical_skill", "Linux administration", "must_have"),
                ("technical_skill", "Docker", "must_have"),
                ("technical_skill", "Oracle", "preferred"),
                ("language", "English C1", "must_have"),
                ("contract", "Permanent full-time", "unspecified"),
            ):
                conn.execute("INSERT INTO job_facts (job_id, category, value, importance) VALUES (1, ?, ?, ?)",
                             (category, value, importance))

    def tearDown(self):
        self.temp.cleanup()

    def test_role_skills_and_commute_handling(self):
        job = {"title": "DevOps Engineer", "contract_type": "Permanent", "working_hours": "Full time"}
        facts = [
            {"category": "technical_skill", "value": "Linux", "importance": "must_have"},
            {"category": "technical_skill", "value": "Docker", "importance": "must_have"},
            {"category": "technical_skill", "value": "Oracle", "importance": "preferred"},
        ]
        profile = {"target_roles": ["DevOps Engineer"], "skills": ["Linux", "Docker"],
                   "languages": {}, "employment": {"types": ["full_time"]}}
        score, category, notes = match_job(job, facts, profile)
        self.assertGreaterEqual(score, 80)
        self.assertIn(category, ("Excellent", "Good"))
        self.assertIn("Commute not verified", notes)

    def test_missing_current_parser_success_is_pending(self):
        with connect(self.db) as conn:
            conn.execute("DELETE FROM parser_runs")
        result = run_matching(self.db, self.profile)
        self.assertEqual(result["processed"], 0)
        self.assertEqual(result["pending"], 1)
        with connect(self.db) as conn:
            row = conn.execute("SELECT match_score, match_category FROM jobs WHERE id=1").fetchone()
        self.assertIsNone(row["match_score"])
        self.assertEqual(row["match_category"], "Pending analysis")

    def test_successful_analysis_updates_match_fields(self):
        result = run_matching(self.db, self.profile)
        self.assertEqual(result["processed"], 1)
        with connect(self.db) as conn:
            row = conn.execute("SELECT match_score, match_category, match_notes FROM jobs WHERE id=1").fetchone()
        self.assertIsNotNone(row["match_score"])
        self.assertIsNotNone(row["match_category"])
        self.assertIn("Commute not verified", row["match_notes"])


if __name__ == "__main__":
    unittest.main()
