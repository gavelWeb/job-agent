import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

from app.database import init_db, connect
from app.excel_sync import (
    export_vacancies,
    import_application_data,
    ALL_COLUMNS,
    SHEET_NAME,
)


class TestExcelExport(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.db = self.root / "test.db"
        self.workbook = self.root / "applications.xlsx"

        init_db(self.db)
        self.add_job("1001", "Linux Administrator")

    def tearDown(self):
        self.temp.cleanup()
#---------------------------------------------------
#----------New
    def test_unchanged_application_data_is_detected(self):
        export_vacancies(self.db, self.workbook)

        result = import_application_data(self.db, self.workbook)

        self.assertEqual(result["total"], 1)
        self.assertEqual(result["updated"], 0)
        self.assertEqual(result["unchanged"], 1)

    def test_fully_blank_application_row_is_skipped(self):
        export_vacancies(self.db, self.workbook)

        workbook, ws, headers = self.read_workbook()
        try:
            # A row with other vacancy information but no Job ID
            # or application data should be ignored.
            ws.cell(3, headers["Position"]).value = "Unused row"
            workbook.save(self.workbook)
        finally:
            workbook.close()

        result = import_application_data(self.db, self.workbook)

        self.assertEqual(result["total"], 1)
        self.assertEqual(result["skipped"], 1)
        self.assertEqual(result["updated"], 0)

    def test_missing_excel_row_does_not_delete_database_job(self):
        export_vacancies(self.db, self.workbook)

        workbook, ws, headers = self.read_workbook()
        try:
            ws.delete_rows(2)
            workbook.save(self.workbook)
        finally:
            workbook.close()

        result = import_application_data(self.db, self.workbook)

        self.assertEqual(result["total"], 0)

        with connect(self.db) as conn:
            job = conn.execute(
                "SELECT id, title FROM jobs WHERE id = 1"
            ).fetchone()

        self.assertIsNotNone(job)
        self.assertEqual(job["title"], "Linux Administrator")
#-----new end
    def set_application_fields(self, values):
        workbook, ws, headers = self.read_workbook()
        try:
            for column, value in values.items():
                ws.cell(2, headers[column]).value = value
            workbook.save(self.workbook)
        finally:
            workbook.close()

    def get_database_job(self):
        with connect(self.db) as conn:
            return dict(conn.execute(
                "SELECT * FROM jobs WHERE id = 1"
            ).fetchone())

    def test_import_application_fields(self):
        export_vacancies(self.db, self.workbook)

        self.set_application_fields({
            "Date applied": "2026-12-13",
            "CV path": "/home/user/cv.pdf",
            "Application status": "Applied",
            "Notes": "Follow up next week",
        })

        result = import_application_data(self.db, self.workbook)
        job = self.get_database_job()

        self.assertEqual(result["updated"], 1)
        self.assertEqual(job["date_applied"], "2026-12-13")
        self.assertEqual(job["cv_path"], "/home/user/cv.pdf")
        self.assertEqual(job["application_status"], "Applied")
        self.assertEqual(job["application_notes"], "Follow up next week")

    def test_import_does_not_change_system_fields(self):
        export_vacancies(self.db, self.workbook)
        before = self.get_database_job()

        self.set_application_fields({
            "Date applied": "2026-12-13",
            "Notes": "Test",
        })

        import_application_data(self.db, self.workbook)
        after = self.get_database_job()

        for field in ("title", "company", "location", "description", "url"):
            self.assertEqual(after[field], before[field])

    def test_blank_application_fields_clear_database(self):
        export_vacancies(self.db, self.workbook)

        with connect(self.db) as conn:
            conn.execute("""
                UPDATE jobs
                SET date_applied = ?, cv_path = ?,
                    application_status = ?, application_notes = ?
                WHERE id = 1
            """, ("2026-12-13", "/home/user/cv.pdf", "Applied", "Old note"))

        self.set_application_fields({
            "Date applied": None,
            "CV path": None,
            "Application status": None,
            "Notes": None,
        })

        import_application_data(self.db, self.workbook)
        job = self.get_database_job()

        for field in (
            "date_applied", "cv_path",
            "application_status", "application_notes",
        ):
            self.assertIsNone(job[field])

    def test_unknown_job_id_rejects_entire_import(self):
        export_vacancies(self.db, self.workbook)

        workbook, ws, headers = self.read_workbook()
        try:
            ws.cell(2, headers["Notes"]).value = "Valid update"
            ws.cell(3, headers["Job ID"]).value = 99999
            ws.cell(3, headers["Notes"]).value = "Unknown job"
            workbook.save(self.workbook)
        finally:
            workbook.close()

        with self.assertRaisesRegex(ValueError, "Unknown Job IDs"):
            import_application_data(self.db, self.workbook)

        job = self.get_database_job()
        self.assertIsNone(job["application_notes"])

    def test_duplicate_job_ids_reject_import(self):
        export_vacancies(self.db, self.workbook)

        workbook, ws, headers = self.read_workbook()
        try:
            ws.cell(3, headers["Job ID"]).value = 1
            workbook.save(self.workbook)
        finally:
            workbook.close()

        with self.assertRaisesRegex(ValueError, "Duplicate Job ID"):
            import_application_data(self.db, self.workbook)

    def test_application_data_without_job_id_is_rejected(self):
        export_vacancies(self.db, self.workbook)

        workbook, ws, headers = self.read_workbook()
        try:
            ws.cell(3, headers["Notes"]).value = "No job ID"
            workbook.save(self.workbook)
        finally:
            workbook.close()

        with self.assertRaisesRegex(ValueError, "without Job ID"):
            import_application_data(self.db, self.workbook)
#------------------------------------------------
    def add_job(self, external_id, title):
        with connect(self.db) as conn:
            conn.execute("""
                INSERT INTO jobs (
                    source, external_id, title, company, location,
                    url, description, payment, contract_type,
                    working_hours, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                "jobs.lu",
                external_id,
                title,
                "Example Ltd",
                "Luxembourg",
                "https://example.com/" + external_id,
                "Full vacancy description",
                "€4,500",
                "Permanent",
                "Full time",
                "2026-12-13",
                "2026-12-13",
            ))

    def read_workbook(self):
        workbook = load_workbook(self.workbook)
        ws = workbook[SHEET_NAME]
        headers = {
            cell.value: cell.column
            for cell in ws[1]
        }
        return workbook, ws, headers

    def test_first_export_creates_workbook(self):
        result = export_vacancies(self.db, self.workbook)

        workbook, ws, headers = self.read_workbook()
        try:
            self.assertEqual(workbook.sheetnames, [SHEET_NAME])
            self.assertEqual(result["added"], 1)
            self.assertEqual(ws.max_row, 2)
            self.assertEqual(
                [ws.cell(1, i).value for i in range(1, len(ALL_COLUMNS) + 1)],
                ALL_COLUMNS,
            )
            self.assertEqual(ws.cell(2, headers["Job ID"]).value, 1)
            self.assertIsNone(ws.cell(2, headers["Rank"]).value)
            self.assertIsNone(ws.cell(2, headers["Match score"]).value)
            self.assertEqual(
                ws.cell(2, headers["Position"]).value,
                "Linux Administrator",
            )
        finally:
            workbook.close()

    def test_rank_and_match_fields_are_exported(self):
        with connect(self.db) as conn:
            conn.execute("""
                UPDATE jobs SET match_score = 87.5,
                    match_category = 'Excellent',
                    match_notes = 'Role fit 100%; Skills fit 80%'
                WHERE id = 1
            """)
        export_vacancies(self.db, self.workbook)
        workbook, ws, headers = self.read_workbook()
        try:
            self.assertEqual(ws.cell(2, headers["Rank"]).value, 1)
            self.assertEqual(ws.cell(2, headers["Match score"]).value, 87.5)
            self.assertEqual(ws.cell(2, headers["Match category"]).value, "Excellent")
            self.assertIn("Skills fit", ws.cell(2, headers["Match explanation"]).value)
        finally:
            workbook.close()

    def test_second_export_does_not_duplicate_rows(self):
        export_vacancies(self.db, self.workbook)
        result = export_vacancies(self.db, self.workbook)

        workbook, ws, headers = self.read_workbook()
        try:
            self.assertEqual(result["added"], 0)
            self.assertEqual(result["updated"], 1)
            self.assertEqual(ws.max_row, 2)
        finally:
            workbook.close()

    def test_manual_fields_survive_reexport(self):
        export_vacancies(self.db, self.workbook)

        workbook = load_workbook(self.workbook)
        ws = workbook[SHEET_NAME]
        headers = {
            cell.value: cell.column
            for cell in ws[1]
        }

        ws.cell(2, headers["Date applied"]).value = "2026-12-13"
        ws.cell(2, headers["CV path"]).value = "/home/user/cv.pdf"
        ws.cell(2, headers["Application status"]).value = "Applied"
        ws.cell(2, headers["Notes"]).value = "Follow up next week"
        workbook.save(self.workbook)
        workbook.close()

        export_vacancies(self.db, self.workbook)

        workbook, ws, headers = self.read_workbook()
        try:
            self.assertEqual(
                ws.cell(2, headers["Date applied"]).value,
                "2026-12-13",
            )
            self.assertEqual(
                ws.cell(2, headers["CV path"]).value,
                "/home/user/cv.pdf",
            )
            self.assertEqual(
                ws.cell(2, headers["Application status"]).value,
                "Applied",
            )
            self.assertEqual(
                ws.cell(2, headers["Notes"]).value,
                "Follow up next week",
            )
        finally:
            workbook.close()

    def test_new_vacancy_is_appended(self):
        export_vacancies(self.db, self.workbook)
        self.add_job("1002", "DevOps Engineer")

        result = export_vacancies(self.db, self.workbook)

        workbook, ws, headers = self.read_workbook()
        try:
            self.assertEqual(result["added"], 1)
            self.assertEqual(ws.max_row, 3)
            self.assertEqual(
                ws.cell(3, headers["Position"]).value,
                "DevOps Engineer",
            )
        finally:
            workbook.close()

    def test_duplicate_job_ids_are_rejected(self):
        export_vacancies(self.db, self.workbook)

        workbook = load_workbook(self.workbook)
        ws = workbook[SHEET_NAME]
        headers = {
            str(cell.value).strip(): cell.column
            for cell in ws[1]
            if cell.value is not None
        }
        ws.cell(3, headers["Job ID"]).value = 1
        workbook.save(self.workbook)
        workbook.close()

        with self.assertRaisesRegex(ValueError, "Duplicate Job ID"):
            export_vacancies(self.db, self.workbook)

    def test_blank_row_is_reused(self):
        export_vacancies(self.db, self.workbook)

        workbook = load_workbook(self.workbook)
        ws = workbook[SHEET_NAME]

        # Create an empty row after the existing vacancy.
        ws.cell(3, 1).value = None
        workbook.save(self.workbook)
        workbook.close()

        self.add_job("1002", "DevOps Engineer")
        export_vacancies(self.db, self.workbook)

        workbook, ws, headers = self.read_workbook()
        try:
            self.assertEqual(ws.max_row, 3)
            self.assertEqual(
                ws.cell(3, headers["Position"]).value,
                "DevOps Engineer",
            )
        finally:
            workbook.close()

if __name__ == "__main__":
    unittest.main()
