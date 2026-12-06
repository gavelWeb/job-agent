
#!/usr/bin/env python3

import argparse
import logging
import sqlite3

from datetime import datetime, timezone
from pathlib import Path

from app.ai.llama_client import chat_json, MODEL


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "job_agent.db"

MODEL_NAME = MODEL

MAX_DESCRIPTION_LENGTH = 10000
MAX_FACTS = 20


# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s"
)


# ============================================================
# AI PROMPT
# ============================================================

SYSTEM_PROMPT = """
You are a professional recruitment data extraction system.

Extract up to 20 important facts from the job description.

Rules:
- Use only explicitly supported information.
- Never invent requirements or technologies.
- Avoid duplicate facts.
- Preserve the original meaning.
- Evidence must be quoted or closely reproduced from the description.
- Evidence must contain no more than 15 words.

Return valid JSON only.

Required structure:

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

Allowed categories:
skill,
technology,
responsibility,
experience,
language,
education,
certification,
contract,
location,
other.

Importance:
1 = minor
2 = low
3 = preferred
4 = important
5 = mandatory

Confidence: number between 0 and 1.

Do not return Markdown or explanations.
"""


CATEGORY_MAP = {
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


# ============================================================
# DATABASE
# ============================================================

def connect_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ============================================================
# FACT VALIDATION
# ============================================================

def validate_fact(fact):

    if not isinstance(fact, dict):
        return None

    raw_category = str(
        fact.get("category", "other")
    ).strip().lower()

    category = CATEGORY_MAP.get(
        raw_category,
        "other_requirement"
    )

    value = str(fact.get("value", "")).strip()
    evidence = str(fact.get("evidence", "")).strip()

    if not value or not evidence:
        return None

    try:
        raw_importance = int(fact.get("importance", 3))
        confidence = float(fact.get("confidence", 0.5))
    except (ValueError, TypeError):
        return None

    if not 0 <= confidence <= 1:
        return None

    if not 1 <= raw_importance <= 5:
        return None

    if len(evidence.split()) > 15:
        return None

    if category == "other_requirement" and raw_category not in CATEGORY_MAP:
        return None

    importance = (
        "must_have" if raw_importance >= 4
        else "preferred" if raw_importance == 3
        else "unspecified"
    )

    normalized_value = " ".join(value.lower().split())

    return {
        "category": category,
        "value": value,
        "normalized_value": normalized_value,
        "importance": importance,
        "confidence": confidence,
        "evidence": evidence
    }


# ============================================================
# SAVE FACTS
# ============================================================

def save_facts(conn, job_id, facts):

    now = datetime.now(timezone.utc).isoformat()
    saved = 0

    for raw_fact in facts[:MAX_FACTS]:

        fact = validate_fact(raw_fact)

        if fact is None:
            continue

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
                job_id,
                category,
                normalized_value,
                evidence
            )
            DO UPDATE SET
                value = excluded.value,
                importance = excluded.importance,
                confidence = excluded.confidence,
                extraction_method = 'ai',
                updated_at = excluded.updated_at
        """, (
            job_id,
            fact["category"],
            fact["value"],
            fact["normalized_value"],
            fact["importance"],
            fact["evidence"],
            fact["confidence"],
            now,
            now
        ))

        saved += 1

    return saved


# ============================================================
# PROCESS JOB
# ============================================================

def process_job(conn, job):

    job_id = job["id"]

    logging.info(
        "Analyzing job #%s: %s | %s",
        job_id,
        job["title"],
        job["company"]
    )

    description = job["description"]

    if not description or not description.strip():
        raise ValueError("Job description is empty")

    user_prompt = f"""
Job title: {job['title']}
Company: {job['company'] or 'Unknown'}
Location: {job['location'] or 'Unknown'}

Job description:
{description[:MAX_DESCRIPTION_LENGTH]}

Extract important facts.
Return JSON only.
"""

    result = chat_json(
        SYSTEM_PROMPT,
        user_prompt,
        max_tokens=2048
    )

    facts = result.get("facts")

    if not isinstance(facts, list):
        raise ValueError("Invalid or missing facts array")

    if not facts:
        raise ValueError("AI returned no facts")

    saved = save_facts(conn, job_id, facts)

    now = datetime.now(timezone.utc).isoformat()

    conn.execute("""
        INSERT INTO parser_runs (
            job_id,
            model,
            status,
            facts_count,
            created_at
        )
        VALUES (?, ?, 'success', ?, ?)
    """, (
        job_id,
        MODEL_NAME,
        saved,
        now
    ))

    conn.commit()

    logging.info(
        "Job #%s completed: %d facts saved",
        job_id,
        saved
    )

    return saved


# ============================================================
# MAIN
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="AI-powered job description parser"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=5
    )

    parser.add_argument(
        "--job-id",
        type=int
    )

    parser.add_argument(
        "--retry-errors",
        action="store_true"
    )

    args = parser.parse_args()

    if args.limit < 1:
        parser.error("--limit must be at least 1")

    conn = connect_db()

    try:

        if args.job_id is not None:

            jobs = conn.execute("""
                SELECT id, title, company, location, description
                FROM jobs
                WHERE id = ?
                  AND description IS NOT NULL
                  AND TRIM(description) != ''
            """, (args.job_id,)).fetchall()

        else:

            status_filter = (
                "p.status IN ('error')"
                if args.retry_errors
                else "p.status IN ('success', 'error')"
            )

            jobs = conn.execute(f"""
                SELECT
                    j.id,
                    j.title,
                    j.company,
                    j.location,
                    j.description
                FROM jobs j
                WHERE j.description IS NOT NULL
                  AND TRIM(j.description) != ''
                  AND NOT EXISTS (
                      SELECT 1
                      FROM parser_runs p
                      WHERE p.job_id = j.id
                        AND {status_filter}
                  )
                ORDER BY j.id
                LIMIT ?
            """, (args.limit,)).fetchall()

        logging.info("Jobs selected: %d", len(jobs))

        for job in jobs:

            try:
                process_job(conn, job)

            except Exception as exc:

                conn.rollback()

                now = datetime.now(
                    timezone.utc
                ).isoformat()

                conn.execute("""
                    INSERT INTO parser_runs (
                        job_id,
                        model,
                        status,
                        facts_count,
                        error,
                        created_at
                    )
                    VALUES (?, ?, 'error', 0, ?, ?)
                """, (
                    job["id"],
                    MODEL_NAME,
                    str(exc),
                    now
                ))

                conn.commit()

                logging.exception(
                    "Job #%s failed",
                    job["id"]
                )

    finally:
        conn.close()


if __name__ == "__main__":
    main()
