import asyncio

from app.sources.jobs_lu_details import main as fetch_job_details
from app.database import init_db, import_listings, show_stats
from app.sources.jobs_lu import scrape_jobs
from app.excel_sync import (
    WORKBOOK_PATH,
    import_application_data,
    export_vacancies,
)



def main(refresh_details=False):
    print("=" * 60)
    print("JOB AGENT")
    print("Native Linux Job Search Automation")
    print("=" * 60)

    # 1. Initialize database
    print("\n[1/7] Initializing database...")
    init_db()

    # 2. Collect vacancies
    print("\n[2/7] Collecting Jobs.lu vacancies...")
    jobs = asyncio.run(scrape_jobs())

    # 3. Import listings into SQLite
    print("\n[3/7] Importing vacancies into database...")
    import_listings()

    # 4. Fetch full vacancy descriptions
    print("\n[4/7] Fetching full vacancy descriptions...")
    asyncio.run(fetch_job_details(refresh=refresh_details))

    # 5. Import manual application data
    print("\n[5/7] Importing application data from Excel...")
    if WORKBOOK_PATH.exists():
        import_application_data()
    else:
        print("No Excel workbook found. Initial import skipped.")

    # 6. Export updated vacancies
    print("\n[6/7] Exporting vacancies to Excel...")
    export_vacancies()

    # 7. Display statistics
    print("\n[7/7] Database statistics...")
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
    args = parser.parse_args()
    main(refresh_details=args.refresh_details)
