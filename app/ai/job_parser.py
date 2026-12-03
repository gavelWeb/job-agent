cat > app/ai/job_parser.py <<'PY'
import argparse
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from app.ai.llama_client import chat_json, MODEL


ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "job_agent.db"

PROMPT_VERSION = "job-facts-v1"

CATEGORIES = {
    "technical_skill",
    "language",
    "experience",
    "education",
    "certification",
    "responsibility",
    "soft_skill",
    "other_requirement"
}

IMPORTANCE = {
    "must_have",
    "preferred",
    "unspecified"
}

SYSTEM_PROMPT = """
You are a precise recruitment data extraction engine.

Extract facts explicitly stated in the supplied job description.

Return one JSON object with this structure:
{
  "facts": [
    {
      "category": "technical_skill",
      "value": "Docker",
      "normalized_value": "docker",
      "importance": "must_have",
      "evidence": "Maîtrise de Docker.",
      "confidence": 0.99
    }
  ]
}

Allowed categories:
technical_skill, language, experience, education,
certification, responsibility, soft_skill, other_requirement.

Allowed importance values:
must_have, preferred, unspecified.

Rules:
1. Never invent or infer requirements not stated in the text.
2. Evidence must be copied verbatim from the job description.
3. Use must_have only for explicitly mandatory requirements.
4. Use preferred for explicitly desirable, optional or advantageous items.
5. Use unspecified when importance is not clear.
6. Keep individual facts separate.
7. Do not duplicate the same fact.
8. Preserve the language of the original evidence.
9. normalized_value must be lowercase and concise.
10. confidence must be a number between 0 and 1.
11. Return valid JSON only. No Markdown.
12. If no facts can be extracted, return {"facts": []}.
"""


def now():
    return datetime.now(timezone.utc).isoformat()


def normalize_text(value):
    return re.sub(r"\s+", " ", value or "").strip().casefold()


def prepare_database():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS parser_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                model TEXT NOT NULL,
                prompt_version TEXT NOT NULL,
                status TEXT NOT NULL,
                facts_count INTEGER DEFAULT 0,
                error TEXT,
                started_at TEXT NOT NULL,
                completed_at TEXT,
                FOREIGN KEY(job_id) REFERENCES jobs(id) ON DELETE CASCADE,
                UNIQUE(job_id, model, prompt_version)
            )
        """)


def get_jobs(limit=None, job_id=None):
    query = """
        SELECT j.id, j.external_id, j.title, j.company,
               j.location, j.description
        FROM jobs j
        LEFT JOIN parser_runs p
          ON p.job_id = j.id
         AND p.model = ?
         AND p.prompt_version = ?
         AND p.status = 'success'
        WHERE j.source = 'jobs.lu'
          AND COALESCE(j.description, '') != ''
          AND p.id IS NULL
    """

    params = [MODEL, PROMPT_VERSION]

    if job_id is not None:
        query += " AND j.id = ?"
        params.append(job_id)

    query += " ORDER BY j.id"

    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute(query, params).fetchall()


def extract_facts(job):
    user_prompt = f"""
Extract structured facts from this job advertisement.

JOB TITLE: {job['title'] or ''}
COMPANY: {job['company'] or ''}
LOCATION: {job['location'] or ''}

JOB DESCRIPTION:
{job['description']}

Return the JSON object described in your system instructions.
"""

    result = chat_json(
        SYSTEM_PROMPT,
        user_prompt,
        max_tokens=2048
    )

    facts = result.get("facts")

    if not isinstance(facts, list):
        raise ValueError("Model response does not contain a facts array")

    description = normalize_text(job["description"])
    validated = []

    for fact in facts:
        if not isinstance(fact, dict):
            continue

        category = fact.get("category")
        value = str(fact.get("value") or "").strip()
        evidence = str(fact.get("evidence") or "").strip()
        importance = fact.get("importance", "unspecified")

        if category not in CATEGORIES:
            continue

        if importance not in IMPORTANCE:
            importance = "unspecified"

        if not value or not evidence:
            continue

        # Reject evidence that cannot be found in the original description.
        if normalize_text(evidence) not in description:
            continue

        normalized = str(
            fact.get("normalized_value") or value.lower()
        ).strip().lower()

        if not normalized:
            continue

        try:
            confidence = float(fact.get("confidence", 0.7))
        except (TypeError, ValueError):
            confidence = 0.7

        confidence = max(0.0, min(1.0, confidence))

        validated.append({
            "category": category,
            "value": value,
            "normalized_value": normalized,
            "importance": importance,
            "evidence": evidence,
            "confidence": confidence
        })

    return validated


def save_facts(job_id, facts):
    timestamp = now()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys=ON")

        # Replace facts from previous AI parser runs.
        conn.execute("""
            DELETE FROM job_facts
            WHERE job_id = ?
              AND extraction_method = 'ai'
        """, (job_id,))

        for fact in facts:
            conn.execute("""
                INSERT OR IGNORE INTO job_facts (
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
            """, (
                job_id,
                fact["category"],
                fact["value"],
                fact["normalized_value"],
                fact["importance"],
                fact["evidence"],
                fact["confidence"],
                timestamp,
                timestamp
            ))


def record_success(job_id, facts_count):
    timestamp = now()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO parser_runs (
                job_id, model, prompt_version, status,
                facts_count, started_at, completed_at
            )
            VALUES (?, ?, ?, 'success', ?, ?, ?)
            ON CONFLICT(job_id, model, prompt_version)
            DO UPDATE SET
                status = 'success',
                facts_count = excluded.facts_count,
                error = NULL,
                completed_at = excluded.completed_at
        """, (
            job_id, MODEL, PROMPT_VERSION,
            facts_count, timestamp, timestamp
        ))


def record_failure(job_id, error):
    timestamp = now()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO parser_runs (
                job_id, model, prompt_version, status,
                error, started_at, completed_at
            )
            VALUES (?, ?, ?, 'failed', ?, ?, ?)
            ON CONFLICT(job_id, model, prompt_version)
            DO UPDATE SET
                status = 'failed',
                error = excluded.error,
                completed_at = excluded.completed_at
        """, (
            job_id, MODEL, PROMPT_VERSION,
            str(error)[:4000], timestamp, timestamp
        ))


def process_job(job):
    print(
        f"\n[{job['id']}] {job['external_id']} "
        f"- {job['title']}"
    )

    try:
        facts = extract_facts(job)
        save_facts(job["id"], facts)
        record_success(job["id"], len(facts))

        print(f"  Extracted facts: {len(facts)}")

        for fact in facts:
            print(
                f"  [{fact['importance']}] "
                f"{fact['category']}: {fact['value']}"
            )

        return True

    except Exception as exc:
        record_failure(job["id"], exc)
        print(f"  ERROR: {exc}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="AI-assisted job description parser"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=1,
        help="Maximum number of jobs to process (default: 1)"
    )

    parser.add_argument(
        "--all",
        action="store_true",
        help="Process all pending jobs"
    )

    parser.add_argument(
        "--job-id",
        type=int,
        help="Process a specific internal database job ID"
    )

    args = parser.parse_args()

    if not DB_PATH.exists():
        raise FileNotFoundError(DB_PATH)

    prepare_database()

    limit = None if args.all or args.job_id else args.limit
    jobs = get_jobs(limit=limit, job_id=args.job_id)

    print("===== AI JOB PARSER =====")
    print(f"Model: {MODEL}")
    print(f"Prompt version: {PROMPT_VERSION}")
    print(f"Jobs pending: {len(jobs)}")

    success = 0
    failed = 0

    for job in jobs:
        if process_job(job):
            success += 1
        else:
            failed += 1

    print("\n===== PARSER SUMMARY =====")
    print(f"Successful: {success}")
    print(f"Failed:     {failed}")
    print(f"Database:   {DB_PATH}")


if __name__ == "__main__":
    main()
PY
