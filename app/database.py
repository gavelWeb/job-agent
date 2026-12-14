import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "job_agent.db"
LISTINGS_FILE = DATA_DIR / "jobs_lu_latest.json"


@contextmanager
def connect(db_path=DB_PATH):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db(db_path=DB_PATH):

    with connect(db_path) as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            external_id TEXT NOT NULL,
            title TEXT,
            company TEXT,
            location TEXT,
            url TEXT,
            listing_status TEXT,
            payment TEXT,
            contract_type TEXT,
            working_hours TEXT,
            last_updated TEXT,
            description TEXT,
            requirements TEXT,
            scraped_at TEXT,
            details_scraped_at TEXT,
            match_score REAL,
            match_category TEXT,
            match_notes TEXT,
            processing_status TEXT DEFAULT 'new',
            raw_json TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE(source, external_id)
        );

        CREATE INDEX IF NOT EXISTS idx_jobs_source
            ON jobs(source);

        CREATE INDEX IF NOT EXISTS idx_jobs_status
            ON jobs(processing_status);

        CREATE INDEX IF NOT EXISTS idx_jobs_score
            ON jobs(match_score);
        """)
        # Add application tracking fields to existing databases.
        existing_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(jobs)").fetchall()
        }

        application_columns = {
            "match_category": "TEXT",
            "date_applied": "TEXT",
            "cv_path": "TEXT",
            "application_status": "TEXT",
            "application_notes": "TEXT",
        }

        for column, column_type in application_columns.items():
            if column not in existing_columns:
                conn.execute(
                    f"ALTER TABLE jobs ADD COLUMN {column} {column_type}"
                )
    print(f"Database initialized: {Path(db_path)}")


def import_listings(path=LISTINGS_FILE, db_path=DB_PATH):
    if not path.exists():
        raise FileNotFoundError(f"Listings file not found: {path}")

    with path.open(encoding="utf-8") as file:
        listings = json.load(file)

    now = datetime.now(timezone.utc).isoformat()
    inserted = 0
    updated = 0

    with connect(db_path) as conn:
        for job in listings:
            source = job.get("source", "jobs.lu")
            external_id = str(job.get("id", "")).strip()

            if not external_id:
                continue

            existing = conn.execute(
                "SELECT id FROM jobs WHERE source=? AND external_id=?",
                (source, external_id)
            ).fetchone()

            conn.execute("""
                INSERT INTO jobs (
                    source, external_id, title, company, location,
                    url, listing_status, scraped_at, raw_json,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(source, external_id) DO UPDATE SET
                    title=excluded.title,
                    company=excluded.company,
                    location=excluded.location,
                    url=excluded.url,
                    listing_status=excluded.listing_status,
                    scraped_at=excluded.scraped_at,
                    raw_json=excluded.raw_json,
                    updated_at=excluded.updated_at
            """, (
                source,
                external_id,
                job.get("title"),
                job.get("company"),
                job.get("location"),
                job.get("url"),
                job.get("listing_status"),
                job.get("scraped_at"),
                json.dumps(job, ensure_ascii=False),
                now,
                now
            ))

            if existing:
                updated += 1
            else:
                inserted += 1

    print(f"Imported listings: {inserted} new, {updated} updated")
    print(f"Total processed: {inserted + updated}")


def show_stats(db_path=DB_PATH):
    with connect(db_path) as conn:
        total = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        sources = conn.execute("""
            SELECT source, COUNT(*) AS count
            FROM jobs GROUP BY source
        """).fetchall()

    print(f"Total jobs: {total}")
    for row in sources:
        print(f"  {row['source']}: {row['count']}")


if __name__ == "__main__":
    init_db()
    import_listings()
    show_stats()
