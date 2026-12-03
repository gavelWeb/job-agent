
import asyncio

from app.database import init_db, import_listings, show_stats
from app.sources.jobs_lu import scrape_jobs


def main():
    print("=" * 60)
    print("JOB AGENT")
    print("Native Linux Job Search Automation")
    print("=" * 60)

    # 1. Initialize database
    print("\n[1/4] Initializing database...")
    init_db()

    # 2. Collect vacancies
    print("\n[2/4] Collecting Jobs.lu vacancies...")
    jobs = asyncio.run(scrape_jobs())

    # 3. Import into SQLite
    print("\n[3/4] Importing vacancies into database...")
    import_listings()

    # 4. Display statistics
    print("\n[4/4] Database statistics...")
    show_stats()

    print("\n" + "=" * 60)
    print(f"JOB AGENT COMPLETED: {len(jobs)} vacancies collected")
    print("=" * 60)


if __name__ == "__main__":
    main()

