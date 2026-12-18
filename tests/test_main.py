import unittest
from unittest.mock import patch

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
        execution_order = []

        mock_scrape.return_value = ["job1", "job2"]
        mock_workbook.exists.return_value = True

        mock_import_application.side_effect = (
            lambda: execution_order.append("import")
        )
        mock_export.side_effect = (
            lambda: execution_order.append("export")
        )

        with patch.object(job_main, "run_ai_analysis") as mock_analysis, \
             patch.object(job_main, "run_matching") as mock_matching:
            job_main.main(skip_adem=True)
        mock_analysis.assert_called_once_with(limit=5)
        mock_matching.assert_called_once_with()
        mock_fetch_details.assert_called_once_with(refresh=False)
        mock_import_application.assert_called_once_with()
        mock_export.assert_called_once_with()
        mock_stats.assert_called_once_with()

        self.assertEqual(execution_order, ["import", "export"])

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

        with patch.object(job_main, "run_ai_analysis"), patch.object(job_main, "run_matching"):
            job_main.main(skip_adem=True)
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
        mock_import_application.side_effect = ValueError("Invalid workbook")

        with patch.object(job_main, "run_ai_analysis"), patch.object(job_main, "run_matching"):
            with self.assertRaisesRegex(ValueError, "Invalid workbook"):
                job_main.main(skip_adem=True)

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

        with patch.object(job_main, "run_ai_analysis"), patch.object(job_main, "run_matching"):
            job_main.main(refresh_details=True, skip_adem=True)
        mock_fetch_details.assert_called_once_with(refresh=True)


if __name__ == "__main__":
    unittest.main()
