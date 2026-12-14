import asyncio
import subprocess
import sys

from app.job_matcher import run_matching
from app.sources.jobs_lu_details import main as fetch_job_details
from app.database import init_db, import_listings, show_stats
from app.sources.jobs_lu import scrape_jobs
from app.excel_sync import (
    WORKBOOK_PATH,
    import_application_data,
    export_vacancies,
)



def run_ai_analysis(limit=5):
    """Run a bounded parser batch; matching and export continue if it fails."""
    print(f"\nRunning AI analysis (batch limit: {limit})...")
    try:
        result = subprocess.run(
            [sys.executable, "-m", "app.ai.job_parser", "--limit", str(limit)],
            check=False,
        )
        if result.returncode:
            print(f"AI parser exited with status {result.returncode}; continuing.")
        return result.returncode
    except OSError as exc:
        print(f"Could not start AI parser: {exc}")
        return None


def main(refresh_details=False, analysis_limit=5):
    print("=" * 60)
    print("JOB AGENT")
    print("Native Linux Job Search Automation")
    print("=" * 60)

    # 1. Initialize database
    print("\n[1/9] Initializing database...")
    init_db()

    # 2. Collect vacancies
    print("\n[2/9] Collecting Jobs.lu vacancies...")
    jobs = asyncio.run(scrape_jobs())

    # 3. Import listings into SQLite
    print("\n[3/9] Importing vacancies into database...")
    import_listings()

    # 4. Fetch full vacancy descriptions
    print("\n[4/9] Fetching full vacancy descriptions...")
    asyncio.run(fetch_job_details(refresh=refresh_details))

    # 5. Process a bounded batch of new vacancies
    print("\n[5/9] AI analysis...")
    run_ai_analysis(limit=analysis_limit)

    # 6. Recalculate profile fit using current-version facts
    print("\n[6/9] Profile matching and ranking...")
    run_matching()

    # 7. Import manual application data
    print("\n[7/9] Importing application data from Excel...")
    if WORKBOOK_PATH.exists():
        import_application_data()
    else:
        print("No Excel workbook found. Initial import skipped.")

    # 8. Export ranked vacancies
    print("\n[8/9] Exporting ranked vacancies to Excel...")
    export_vacancies()

    # 9. Display statistics
    print("\n[9/9] Database statistics...")
    show_stats()

    print("\n" + "=" * 60)
    print(f"JOB AGENT COMPLETED: {len(jobs)} vacancies collected")
    print("=" * 60)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Job Agent")
    parser.add_argument(
        "--refresh-details",
        action="store_true",
        help="Refetch all vacancy descriptions"
    )
    parser.add_argument(
        "--analysis-limit", type=int, default=5,
        help="Maximum number of new vacancies sent to the AI parser per run",
    )
    args = parser.parse_args()
    if args.analysis_limit < 1:
        parser.error("--analysis-limit must be at least 1")
    main(refresh_details=args.refresh_details, analysis_limit=args.analysis_limit)
