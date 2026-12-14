import json
import tempfile
import unittest
from pathlib import Path

from app.database import init_db, import_listings, connect


class TestListingImport(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.db_path = self.root / "test.db"
        self.listings_path = self.root / "listings.json"

        init_db(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def write_listings(self, listings):
        self.listings_path.write_text(
            json.dumps(listings, ensure_ascii=False),
            encoding="utf-8"
        )

    def get_jobs(self):
        with connect(self.db_path) as conn:
            return conn.execute(
                "SELECT * FROM jobs ORDER BY external_id"
            ).fetchall()

    def test_same_job_id_updates_existing_record(self):
        self.write_listings([{
            "id": "1001",
            "title": "Linux Administrator",
            "company": "Example Ltd",
            "location": "Luxembourg"
        }])
        import_listings(self.listings_path, self.db_path)

        self.write_listings([{
            "id": "1001",
            "title": "Senior Linux Administrator",
            "company": "Example Ltd",
            "location": "Mersch"
        }])
        import_listings(self.listings_path, self.db_path)

        jobs = self.get_jobs()

        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "Senior Linux Administrator")
        self.assertEqual(jobs[0]["location"], "Mersch")

    def test_different_job_ids_remain_separate(self):
        self.write_listings([
            {
                "id": "2001",
                "title": "Linux Administrator",
                "company": "Example Ltd"
            },
            {
                "id": "2002",
                "title": "Linux Administrator",
                "company": "Example Ltd"
            }
        ])
        import_listings(self.listings_path, self.db_path)

        jobs = self.get_jobs()

        self.assertEqual(len(jobs), 2)
        self.assertEqual(
            {job["external_id"] for job in jobs},
            {"2001", "2002"}
        )

    def test_listing_update_preserves_existing_data_and_facts(self):
        self.write_listings([{
            "id": "3001",
            "title": "Linux Administrator",
            "company": "Example Ltd"
        }])
        import_listings(self.listings_path, self.db_path)

        with connect(self.db_path) as conn:
            job = conn.execute(
                "SELECT id FROM jobs WHERE external_id = '3001'"
            ).fetchone()
            job_id = job["id"]

            conn.execute("""
                UPDATE jobs SET
                    description = 'Full vacancy description',
                    requirements = 'Linux, Docker',
                    match_score = 85,
                    match_category = 'Excellent',
                    match_notes = 'Strong technical match',
                    processing_status = 'processed'
                WHERE id = ?
            """, (job_id,))

            conn.execute("""
                CREATE TABLE job_facts (
                    id INTEGER PRIMARY KEY,
                    job_id INTEGER NOT NULL,
                    category TEXT NOT NULL,
                    value TEXT NOT NULL
                )
            """)

            conn.execute("""
                INSERT INTO job_facts (job_id, category, value)
                VALUES (?, 'technical_skill', 'Docker')
            """, (job_id,))

        self.write_listings([{
            "id": "3001",
            "title": "Senior Linux Administrator",
            "company": "Example Ltd",
            "location": "Luxembourg"
        }])
        import_listings(self.listings_path, self.db_path)

        with connect(self.db_path) as conn:
            job = conn.execute(
                "SELECT * FROM jobs WHERE external_id = '3001'"
            ).fetchone()

            facts = conn.execute(
                "SELECT category, value FROM job_facts WHERE job_id = ?",
                (job_id,)
            ).fetchall()

        self.assertEqual(job["title"], "Senior Linux Administrator")
        self.assertEqual(job["description"], "Full vacancy description")
        self.assertEqual(job["requirements"], "Linux, Docker")
        self.assertEqual(job["match_score"], 85)
        self.assertEqual(job["match_category"], "Excellent")
        self.assertEqual(job["match_notes"], "Strong technical match")
        self.assertEqual(job["processing_status"], "processed")
        self.assertEqual(len(facts), 1)
        self.assertEqual(facts[0]["value"], "Docker")

class TestApplicationTrackingMigration(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "migration_test.db"

    def tearDown(self):
        self.temp_dir.cleanup()

    def get_columns(self):
        with connect(self.db_path) as conn:
            return {
                row["name"]
                for row in conn.execute(
                    "PRAGMA table_info(jobs)"
                ).fetchall()
            }

    def test_new_database_has_application_columns(self):
        init_db(self.db_path)

        columns = self.get_columns()

        self.assertTrue({
            "match_category",
            "date_applied",
            "cv_path",
            "application_status",
            "application_notes",
        }.issubset(columns))

    def test_existing_database_is_migrated_without_data_loss(self):
        # Simulate a database created before application tracking existed.
        with connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE jobs (
                    id INTEGER PRIMARY KEY,
                    source TEXT NOT NULL,
                    external_id TEXT NOT NULL,
                    processing_status TEXT,
                    match_score REAL
                )
            """)
            conn.execute("""
                INSERT INTO jobs (
                    id, source, external_id, processing_status, match_score
                )
                VALUES (1, 'jobs.lu', '12345', 'processed', 85)
            """)

        init_db(self.db_path)

        with connect(self.db_path) as conn:
            job = conn.execute(
                "SELECT * FROM jobs WHERE id = 1"
            ).fetchone()

        self.assertEqual(job["external_id"], "12345")
        self.assertEqual(job["processing_status"], "processed")
        self.assertEqual(job["match_score"], 85)

        for column in (
            "match_category",
            "date_applied",
            "cv_path",
            "application_status",
            "application_notes",
        ):
            self.assertIn(column, job.keys())
            self.assertIsNone(job[column])

    def test_migration_is_idempotent(self):
        init_db(self.db_path)
        init_db(self.db_path)

        columns = self.get_columns()

        self.assertTrue({
            "date_applied",
            "cv_path",
            "application_status",
            "application_notes",
        }.issubset(columns))

if __name__ == "__main__":

    unittest.main()
