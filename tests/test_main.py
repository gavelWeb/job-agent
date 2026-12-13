
import unittest
from pathlib import Path
from unittest.mock import call, patch

from app import main as job_main


class TestMainWorkflow(unittest.TestCase):

    @patch("app.main.show_stats")
    @patch("app.main.export_vacancies")
    @patch("app.main.import_application_data")
    @patch("app.main.WORKBOOK_PATH")
    @patch("app.main.fetch_job_details")
    @patch("app.main.import_listings")
    @patch("app.main.scrape_jobs")
    @patch("app.main.init_db")
    def test_existing_workbook_imports_before_export(
        self,
        mock_init_db,
        mock_scrape,
        mock_import_listings,
        mock_fetch_details,
        mock_workbook,
        mock_import_application,
        mock_export,
        mock_stats,
    ):
        mock_scrape.return_value = ["job1", "job2"]
        mock_workbook.exists.return_value = True

        job_main.main()

        self.assertEqual(
            mock_init_db.call_count, 1
        )
        self.assertEqual(
            mock_scrape.call_count, 1
        )
        self.assertEqual(
            mock_import_listings.call_count, 1
        )
        mock_fetch_details.assert_called_once_with(
            refresh=False
        )
        mock_import_application.assert_called_once_with()
        mock_export.assert_called_once_with()
        mock_stats.assert_called_once_with()

        self.assertEqual(
            execution_order,
            ["import", "export"],
        )

    @patch("app.main.show_stats")
    @patch("app.main.export_vacancies")
    @patch("app.main.import_application_data")
    @patch("app.main.WORKBOOK_PATH")
    @patch("app.main.fetch_job_details")
    @patch("app.main.import_listings")
    @patch("app.main.scrape_jobs")
    @patch("app.main.init_db")
    def test_missing_workbook_skips_import_but_exports(
        self,
        mock_init_db,
        mock_scrape,
        mock_import_listings,
        mock_fetch_details,
        mock_workbook,
        mock_import_application,
        mock_export,
        mock_stats,
    ):
        mock_scrape.return_value = []
        mock_workbook.exists.return_value = False

        execution_order = []

        mock_import_application.side_effect = (
            lambda: execution_order.append("import")
        )
        mock_export.side_effect = (
            lambda: execution_order.append("export")
        )

        job_main.main()

        mock_import_application.assert_not_called()
        mock_export.assert_called_once_with()
        mock_stats.assert_called_once_with()

    @patch("app.main.show_stats")
    @patch("app.main.export_vacancies")
    @patch("app.main.import_application_data")
    @patch("app.main.WORKBOOK_PATH")
    @patch("app.main.fetch_job_details")
    @patch("app.main.import_listings")
    @patch("app.main.scrape_jobs")
    @patch("app.main.init_db")
    def test_import_failure_prevents_export(
        self,
        mock_init_db,
        mock_scrape,
        mock_import_listings,
        mock_fetch_details,
        mock_workbook,
        mock_import_application,
        mock_export,
        mock_stats,
    ):
        mock_scrape.return_value = []
        mock_workbook.exists.return_value = True
        mock_import_application.side_effect = ValueError(
            "Invalid workbook"
        )

        with self.assertRaisesRegex(
            ValueError, "Invalid workbook"
        ):
            job_main.main()

        mock_export.assert_not_called()
        mock_stats.assert_not_called()

    @patch("app.main.show_stats")
    @patch("app.main.export_vacancies")
    @patch("app.main.import_application_data")
    @patch("app.main.WORKBOOK_PATH")
    @patch("app.main.fetch_job_details")
    @patch("app.main.import_listings")
    @patch("app.main.scrape_jobs")
    @patch("app.main.init_db")
    def test_refresh_details_flag_is_forwarded(
        self,
        mock_init_db,
        mock_scrape,
        mock_import_listings,
        mock_fetch_details,
        mock_workbook,
        mock_import_application,
        mock_export,
        mock_stats,
    ):
        mock_scrape.return_value = []
        mock_workbook.exists.return_value = False

        job_main.main(refresh_details=True)

        mock_fetch_details.assert_called_once_with(
            refresh=True
        )


if __name__ == "__main__":
    unittest.main()
