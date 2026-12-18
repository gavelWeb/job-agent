import argparse
import asyncio
import subprocess
import sys

from app.job_matcher import run_matching
from app.sources.jobs_lu_details import main as fetch_job_details
from app.database import init_db, import_listings, show_stats
from app.sources.jobs_lu import scrape_jobs
from app.sources.adem import OUTPUT_FILE as ADEM_OUTPUT_FILE
from app.sources.adem import scrape_jobs as scrape_adem_jobs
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


def main(refresh_details=False, analysis_limit=5, skip_adem=False):
    print("=" * 60)
    print("JOB AGENT")
    print("Native Linux Job Search Automation")
    print("=" * 60)

    print("\n[1/10] Initializing database...")
    init_db()

    print("\n[2/10] Collecting Jobs.lu vacancies...")
    jobs_lu = asyncio.run(scrape_jobs())

    print("\n[3/10] Importing Jobs.lu vacancies...")
    import_listings()

    print("\n[4/10] Fetching Jobs.lu descriptions...")
    asyncio.run(fetch_job_details(refresh=refresh_details))

    adem_jobs = []
    if not skip_adem:
        print("\n[5/10] Collecting public ADEM JobBoard vacancies...")
        adem_jobs = asyncio.run(scrape_adem_jobs())
        print("\n[6/10] Importing ADEM vacancies...")
        import_listings(path=ADEM_OUTPUT_FILE)
    else:
        print("\n[5-6/10] ADEM collection skipped by request.")

    print("\n[7/10] AI analysis...")
    run_ai_analysis(limit=analysis_limit)

    print("\n[8/10] Profile matching and ranking...")
    run_matching()

    print("\n[9/10] Synchronizing and exporting Excel...")
    if WORKBOOK_PATH.exists():
        import_application_data()
    else:
        print("No Excel workbook found. Initial import skipped.")
    export_vacancies()

    print("\n[10/10] Database statistics...")
    show_stats()

    print("\n" + "=" * 60)
    print(
        f"JOB AGENT COMPLETED: {len(jobs_lu)} Jobs.lu + "
        f"{len(adem_jobs)} ADEM vacancies collected"
    )
    print("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Job Agent")
    parser.add_argument(
        "--refresh-details",
        action="store_true",
        help="Refetch all Jobs.lu vacancy descriptions",
    )
    parser.add_argument(
        "--analysis-limit", type=int, default=5,
        help="Maximum number of new vacancies sent to the AI parser per run",
    )
    parser.add_argument(
        "--skip-adem",
        action="store_true",
        help="Skip ADEM JobBoard collection for this run",
    )
    args = parser.parse_args()
    if args.analysis_limit < 1:
        parser.error("--analysis-limit must be at least 1")
    main(
        refresh_details=args.refresh_details,
        analysis_limit=args.analysis_limit,
        skip_adem=args.skip_adem,
    )
