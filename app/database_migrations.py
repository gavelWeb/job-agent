import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "job_agent.db"


def migrate():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys=ON")

        conn.executescript("""
        CREATE TABLE IF NOT EXISTS job_facts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            job_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            value TEXT NOT NULL,
            normalized_value TEXT,

            importance TEXT NOT NULL DEFAULT 'unspecified',
            evidence TEXT NOT NULL,

            extraction_method TEXT NOT NULL DEFAULT 'rule_based',
            confidence REAL NOT NULL DEFAULT 1.0,

            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,

            FOREIGN KEY(job_id)
                REFERENCES jobs(id)
                ON DELETE CASCADE,

            CHECK(category IN (
                'technical_skill',
                'language',
                'experience',
                'education',
                'certification',
                'responsibility',
                'soft_skill',
                'other_requirement',
                'location',
                'work_authorisation',
                'contract'
            )),

            CHECK(importance IN (
                'must_have',
                'preferred',
                'unspecified'
            )),

            CHECK(extraction_method IN (
                'rule_based',
                'ai',
                'manual'
            )),

            CHECK(confidence >= 0 AND confidence <= 1),

            UNIQUE(job_id, category, normalized_value, evidence)
        );

        CREATE INDEX IF NOT EXISTS idx_job_facts_job
            ON job_facts(job_id);

        CREATE INDEX IF NOT EXISTS idx_job_facts_category
            ON job_facts(category);

        CREATE INDEX IF NOT EXISTS idx_job_facts_normalized
            ON job_facts(normalized_value);

        CREATE INDEX IF NOT EXISTS idx_job_facts_importance
            ON job_facts(importance);
        """)

    print(f"Migration completed: {DB_PATH}")


if __name__ == "__main__":
    migrate()
