cat > app/ai/job_parser.py <<'PY'
import argparse
import json
import logging
import sqlite3
from datetime import datetime, timezone

from app.ai.llama_client import LlamaClient

DB_PATH = "data/job_agent.db"
MODEL_NAME = "Qwen3-8B-Q4_K_M"

SYSTEM_PROMPT = """
You are a job-description information extraction system.
Extract facts only when supported by the supplied job description.
Do not invent missing information.
Return valid JSON only, using this structure:
{
  "facts": [
    {
      "category": "skill",
      "value": "Linux",
      "importance": 5,
      "confidence": 0.95,
      "evidence": "Exact supporting text from the description"
    }
  ]
}

Allowed categories:
skill, technology, responsibility, experience, language,
education, certification, contract, location, other.

Importance must be an integer from 1 to 5.
Confidence must be between 0 and 1.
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


def extract_json(response):
    text = response.strip()

    if text.startswith("```"):
        text = text.split("\n", 1)[-1]
        if text.endswith("```"):
            text = text[:-3]

    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("Model did not return valid JSON")

    return json.loads(text[start:end + 1])


def parse_job(client, job):
    description = job["description"] or ""

    if len(description.strip()) < 50:
        raise ValueError("Job description is empty or too short")

    user_prompt = f"""
Extract structured facts from this job description.

Job title: {job['title']}
Company: {job['company'] or 'Unknown'}
Location: {job['location'] or 'Unknown'}

Job description:
{description}

Return JSON only.
"""

    response = client.chat(
        system=SYSTEM_PROMPT,
        user=user_prompt,
    )

    result = extract_json(response)
    facts = result.get("facts", [])

    if not isinstance(facts, list):
        raise ValueError("Invalid facts format")

    return facts


def save_result(conn, job_id, facts):
    now = datetime.now(timezone.utc).isoformat()

    for fact in facts:
        if not isinstance(fact, dict):
            continue

        category = str(fact.get("category", "other")).strip()
        value = str(fact.get("value", "")).strip()

        if not value:
            continue

        try:
            importance = max(1, min(5, int(fact.get("importance", 3))))
            confidence = max(0.0, min(1.0, float(fact.get("confidence", 0.5))))
        except (TypeError, ValueError):
            importance = 3
            confidence = 0.5

        conn.execute("""
            INSERT INTO job_facts (
                job_id, category, value, importance,
                confidence, evidence, extraction_method, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 'ai', ?)
            ON CONFLICT(job_id, category, value)
            DO UPDATE SET
                importance = excluded.importance,
                confidence = excluded.confidence,
                evidence = excluded.evidence,
                created_at = excluded.created_at
        """, (
            job_id,
            category,
            value,
            importance,
            confidence,
            str(fact.get("evidence", "")),
            now,
        ))

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Extract structured job facts using local llama.cpp"
    )
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--job-id", type=int)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    conn = connect_db()
    ensure_schema(conn)

    if args.job_id:
        jobs = conn.execute("""
            SELECT id, title, company, location, description
            FROM jobs
            WHERE id = ?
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

    if not jobs:
        logging.info("No jobs available for parsing.")
        conn.close()
        return

    client = LlamaClient()

    for job in jobs:
        logging.info("Parsing job %s: %s", job["id"], job["title"])

        try:
            facts = parse_job(client, job)
            save_result(conn, job["id"], facts)

            conn.execute("""
                INSERT INTO parser_runs (
                    job_id, model, status, facts_count, created_at
                )
                VALUES (?, ?, 'success', ?, ?)
            """, (
                job["id"],
                MODEL_NAME,
                len(facts),
                datetime.now(timezone.utc).isoformat(),
            ))
            conn.commit()

            logging.info("Extracted %d facts.", len(facts))

        except Exception as exc:
            conn.execute("""
                INSERT INTO parser_runs (
                    job_id, model, status, facts_count, error, created_at
                )
                VALUES (?, ?, 'error', 0, ?, ?)
            """, (
                job["id"],
                MODEL_NAME,
                str(exc),
                datetime.now(timezone.utc).isoformat(),
            ))
            conn.commit()

            logging.error("Failed: %s", exc)

    conn.close()


if __name__ == "__main__":
    main()
PY
