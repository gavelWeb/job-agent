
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
