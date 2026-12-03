import argparse
import logging
import sqlite3
from datetime import datetime, timezone

from app.ai.llama_client import chat_json

DB_PATH = "data/job_agent.db"
MODEL_NAME = "Qwen3-8B-GGUF"

# SYSTEM_PROMPT = """
# Extract facts from job descriptions.
# Use only information explicitly supported by the description.
# Return JSON with this structure:
# {
#   "facts": [
#     {
#       "category": "skill",
#       "value": "Linux",
#       "importance": 5,
#       "confidence": 0.95,
#       "evidence": "Supporting text"
#     }
#   ]
# }
# Allowed categories: skill, technology, responsibility, experience,
# language, education, certification, contract, location, other.
# Importance: integer 1-5. Confidence: number 0-1.
# Return JSON only.
# """
SYSTEM_PROMPT = """
Extract up to 20 important facts from the job description.
Use only explicitly supported information.
Avoid duplicates and generic statements.
Return valid JSON only, using this structure:
{
  "facts": [
    {
      "category": "skill",
      "value": "Linux",
      "importance": 5,
      "confidence": 0.95,
      "evidence": "Linux system administration"
    }
  ]
}
Allowed categories: skill, technology, responsibility, experience,
language, education, certification, contract, location, other.
Importance: integer 1-5.
Confidence: number 0-1.
Evidence: maximum 15 words.
No explanations or markdown.
"""

def connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_schema(conn):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS job_facts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            value TEXT NOT NULL,
            importance INTEGER,
            confidence REAL,
            evidence TEXT,
            extraction_method TEXT NOT NULL DEFAULT 'ai',
            created_at TEXT NOT NULL,
            FOREIGN KEY (job_id) REFERENCES jobs(id),
            UNIQUE(job_id, category, value)
        );

        CREATE TABLE IF NOT EXISTS parser_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER NOT NULL,
            model TEXT NOT NULL,
            status TEXT NOT NULL,
            facts_count INTEGER DEFAULT 0,
            error TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (job_id) REFERENCES jobs(id)
        );
    """)
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--job-id", type=int)
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s"
    )

    conn = connect_db()
    ensure_schema(conn)

    if args.job_id:
        jobs = conn.execute("""
            SELECT id, title, company, location, description
            FROM jobs WHERE id = ?
        """, (args.job_id,)).fetchall()
    else:
        jobs = conn.execute("""
            SELECT j.id, j.title, j.company, j.location, j.description
            FROM jobs j
            WHERE j.description IS NOT NULL
              AND TRIM(j.description) != ''
              AND NOT EXISTS (
                  SELECT 1 FROM parser_runs p
                  WHERE p.job_id = j.id AND p.status = 'success'
              )
            ORDER BY j.id
            LIMIT ?
        """, (args.limit,)).fetchall()

    logging.info("Jobs selected: %d", len(jobs))

    for job in jobs:
        logging.info("Parsing #%s: %s", job["id"], job["title"])

        try:
            user_prompt = f"""
Job title: {job['title']}
Company: {job['company'] or 'Unknown'}
Location: {job['location'] or 'Unknown'}

Description:
{job['description'][:5000]}
Extract facts and return JSON.
"""

            result = chat_json(
                SYSTEM_PROMPT,
                user_prompt,
                max_tokens=2048
            )

            facts = result.get("facts", [])
            if not isinstance(facts, list):
                raise ValueError("Invalid facts array")

            now = datetime.now(timezone.utc).isoformat()
            # error #saved = 0
#start of loop
            # for fact in facts:
            #     if not isinstance(fact, dict):
            #         continue
            #
            #     category = str(fact.get("category", "other")).strip()
            #     value = str(fact.get("value", "")).strip()
            #
            #     if not value:
            #         continue
            #
            #     importance = max(1, min(5, int(fact.get("importance", 3))))
            #     confidence = max(
            #         0.0, min(1.0, float(fact.get("confidence", 0.5)))
            #     )
            #
            #     conn.execute("""
            #         INSERT INTO job_facts (
            #             job_id, category, value, importance,
            #             confidence, evidence, extraction_method, created_at
            #         )
            #         VALUES (?, ?, ?, ?, ?, ?, 'ai', ?)
            #         ON CONFLICT(job_id, category, value)
            #         DO UPDATE SET
            #             importance = excluded.importance,
            #             confidence = excluded.confidence,
            #             evidence = excluded.evidence,
            #             created_at = excluded.created_at
            #     """, (
            #         job["id"], category, value, importance,
            #         confidence, str(fact.get("evidence", "")), now
            #     ))
            #     saved += 1
            category_map = {
            "skill": "technical_skill",
            "technology": "technical_skill",
            "responsibility": "responsibility",
            "experience": "experience",
            "language": "language",
            "education": "education",
            "certification": "certification",
            "contract": "other_requirement",
            "location": "other_requirement",
            "other": "other_requirement",
            }

            saved = 0

            for fact in facts:
                if not isinstance(fact, dict):
                    continue

                raw_category = str(fact.get("category", "other")).strip()
                category = category_map.get(
                    raw_category, "other_requirement"
                )

                value = str(fact.get("value", "")).strip()
                evidence = str(fact.get("evidence", "")).strip()

                if not value or not evidence:
                    continue

                normalized_value = " ".join(value.lower().split())

                raw_importance = int(fact.get("importance", 3))

                if raw_importance >= 4:
                    importance = "must_have"
                elif raw_importance == 3:
                    importance = "preferred"
                else:
                    importance = "unspecified"

                confidence = max(
                    0.0,
                    min(1.0, float(fact.get("confidence", 0.5)))
                )

                conn.execute("""
                    INSERT INTO job_facts (
                        job_id,
                        category,
                        value,
                        normalized_value,
                        importance,
                        evidence,
                        extraction_method,
                        confidence,
                        created_at,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, 'ai', ?, ?, ?)
                    ON CONFLICT(
                        job_id, category, normalized_value, evidence
                    )
                    DO UPDATE SET
                        value = excluded.value,
                        importance = excluded.importance,
                        confidence = excluded.confidence,
                        extraction_method = 'ai',
                        updated_at = excluded.updated_at
                """, (
                    job["id"],
                    category,
                    value,
                    normalized_value,
                    importance,
                    evidence,
                    confidence,
                    now,
                    now
                ))

                saved += 1

# conn.commit()
# End of loop
            conn.execute("""
                INSERT INTO parser_runs (
                    job_id, model, status, facts_count, created_at
                )
                VALUES (?, ?, 'success', ?, ?)
            """, (job["id"], MODEL_NAME, saved, now))

            conn.commit()
            logging.info("Saved %d facts", saved)

        except Exception as exc:
            conn.rollback()
            now = datetime.now(timezone.utc).isoformat()

            conn.execute("""
                INSERT INTO parser_runs (
                    job_id, model, status, facts_count, error, created_at
                )
                VALUES (?, ?, 'error', 0, ?, ?)
            """, (job["id"], MODEL_NAME, str(exc), now))
            conn.commit()

            logging.error("Job #%s failed: %s", job["id"], exc)

    conn.close()


if __name__ == "__main__":
    main()
