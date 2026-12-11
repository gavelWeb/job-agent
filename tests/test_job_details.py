
import tempfile
import unittest
from pathlib import Path

from app.database import init_db, connect
from app.sources.jobs_lu_details import (
    prepare_database,
    get_jobs,
    save_details,
    save_error,
)


class TestJobDetails(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "test.db"

        init_db(self.db)
        prepare_database(self.db)

        with connect(self.db) as conn:
            conn.execute("""
                INSERT INTO jobs (
                    source, external_id, title, company, url,
                    description, payment, contract_type,
                    created_at, updated_at
                ) VALUES (
                    'jobs.lu', '12345', 'Original title',
                    'Example Ltd', 'https://example.com/job',
                    'Original full description', 'Original salary',
                    'Permanent', '2026-12-11', '2026-12-11'
                )
            """)

    def tearDown(self):
        self.temp.cleanup()

    def test_incomplete_job_is_selected(self):
        jobs = get_jobs(self.db)
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["external_id"], "12345")

    def test_successful_job_is_not_selected_by_default(self):
        with connect(self.db) as conn:
            conn.execute("""
                UPDATE jobs SET details_scraped_at = '2026-12-11T12:00:00'
            """)

        self.assertEqual(len(get_jobs(self.db)), 0)

    def test_refresh_includes_successful_jobs(self):
        with connect(self.db) as conn:
            conn.execute("""
                UPDATE jobs SET details_scraped_at = '2026-12-11T12:00:00'
            """)

        self.assertEqual(len(get_jobs(self.db, refresh=True)), 1)

    def test_empty_metadata_preserves_existing_values(self):
        with connect(self.db) as conn:
            job_id = conn.execute(
                "SELECT id FROM jobs"
            ).fetchone()["id"]

        save_details(job_id, {
            "title": "",
            "company": "",
            "location": "",
            "payment": "",
            "contract_type": "",
            "working_hours": "",
            "last_updated": "",
            "description": "Updated description"
        }, self.db)

        with connect(self.db) as conn:
            job = conn.execute(
                "SELECT * FROM jobs WHERE id = ?", (job_id,)
            ).fetchone()

        self.assertEqual(job["title"], "Original title")
        self.assertEqual(job["company"], "Example Ltd")
        self.assertEqual(job["payment"], "Original salary")
        self.assertEqual(job["contract_type"], "Permanent")
        self.assertEqual(job["description"], "Updated description")
        self.assertIsNotNone(job["details_scraped_at"])
        self.assertIsNone(job["detail_error"])

    def test_error_remains_eligible_for_retry(self):
        with connect(self.db) as conn:
            job_id = conn.execute(
                "SELECT id FROM jobs"
            ).fetchone()["id"]

        save_error(job_id, "Temporary network error", self.db)

        jobs = get_jobs(self.db)
        self.assertEqual(len(jobs), 1)

        with connect(self.db) as conn:
            job = conn.execute(
                "SELECT detail_error, details_scraped_at FROM jobs"
            ).fetchone()

        self.assertEqual(job["detail_error"], "Temporary network error")
        self.assertIsNone(job["details_scraped_at"])


if __name__ == "__main__":
    unittest.main()

