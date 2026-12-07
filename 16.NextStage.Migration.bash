cd /home/n3/Proj/job-agent

cat > scripts/migrate_job_facts_v2.py <<'PY'
#!/usr/bin/env python3

import sqlite3
from pathlib import Path

DB = Path("data/job_agent.db")

CATEGORIES = """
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
"""

INDEXES = (
    "CREATE INDEX idx_job_facts_job ON job_facts(job_id)",
    "CREATE INDEX idx_job_facts_category ON job_facts(category)",
    "CREATE INDEX idx_job_facts_normalized ON job_facts(normalized_value)",
    "CREATE INDEX idx_job_facts_importance ON job_facts(importance)",
)

conn = sqlite3.connect(DB)
conn.execute("PRAGMA foreign_keys = OFF")

try:
    before = conn.execute(
        "SELECT COUNT(*) FROM job_facts"
    ).fetchone()[0]

    parser_columns = {
        row[1]
        for row in conn.execute("PRAGMA table_info(parser_runs)")
    }

    conn.execute("BEGIN IMMEDIATE")

    conn.execute(f"""
        CREATE TABLE job_facts_new (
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

            CHECK(category IN ({CATEGORIES})),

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
        )
    """)

    conn.execute("""
        INSERT INTO job_facts_new (
            id, job_id, category, value, normalized_value,
            importance, evidence, extraction_method, confidence,
            created_at, updated_at
        )
        SELECT
            id, job_id, category, value, normalized_value,
            importance, evidence, extraction_method, confidence,
            created_at, updated_at
        FROM job_facts
    """)

    conn.execute("DROP TABLE job_facts")
    conn.execute("ALTER TABLE job_facts_new RENAME TO job_facts")

    for index_sql in INDEXES:
        conn.execute(index_sql)

    if "parser_version" not in parser_columns:
        conn.execute("""
            ALTER TABLE parser_runs
            ADD COLUMN parser_version TEXT NOT NULL DEFAULT 'legacy-v1'
        """)

    after = conn.execute(
        "SELECT COUNT(*) FROM job_facts"
    ).fetchone()[0]

    if before != after:
        raise RuntimeError(
            f"Fact count changed during migration: {before} -> {after}"
        )

    fk_errors = conn.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    if fk_errors:
        raise RuntimeError(
            f"Foreign-key check failed: {fk_errors}"
        )

    conn.commit()

    print("Migration completed successfully.")
    print(f"Preserved job facts: {after}")
    print("Added categories: location, work_authorisation, contract")
    print("Added parser_runs.parser_version (legacy-v1 for existing runs)")

except Exception:
    conn.rollback()
    raise

finally:
    conn.execute("PRAGMA foreign_keys = ON")
    conn.close()
PY

python scripts/migrate_job_facts_v2.py
