import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

from app.database import init_db, connect
from app.excel_sync import export_vacancies, ALL_COLUMNS, SHEET_NAME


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
            self.assertEqual(
                ws.cell(2, headers["Position"]).value,
                "Linux Administrator",
            )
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
        ws.cell(3, 1).value = 1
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
