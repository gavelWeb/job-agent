#!/usr/bin/env python3
import threading
import time

import argparse
import logging
import sqlite3

from datetime import datetime, timezone
from pathlib import Path

from app.ai.llama_client import chat_json, MODEL


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "job_agent.db"

MODEL_NAME = MODEL
PARSER_VERSION = "job-facts-v4-llama32-q6k"

MAX_DESCRIPTION_LENGTH = 10000
MAX_FACTS = 15
MAX_EVIDENCE_WORDS = 15

ALLOWED_CATEGORIES = {
    "technical_skill",
    "experience",
    "language",
    "location",
    "work_authorisation",
    "contract",
    "education",
}

ALLOWED_IMPORTANCE = {
    "must_have",
    "preferred",
    "unspecified",
}


LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = None

STATS_INTERVAL = 600  # 10 minutes


def configure_logging():
    """Log to the terminal and to a separate file for this parser run."""
    global LOG_FILE

    LOG_DIR.mkdir(parents=True, exist_ok=True)

    run_stamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S_%f")
    LOG_FILE = LOG_DIR / f"job_parser_{run_stamp}.log"

    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s: %(message)s"
    )

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    file_handler = logging.FileHandler(
        LOG_FILE,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    logging.basicConfig(
        level=logging.INFO,
        handlers=[console_handler, file_handler],
        force=True,
    )

    return LOG_FILE


def format_duration(seconds):
    seconds = max(0, int(seconds))

    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

def statistics_monitor(stats, total, started_at, stop_event):
    """Periodically report parser progress and estimated completion."""

    while not stop_event.wait(STATS_INTERVAL):
        elapsed = time.monotonic() - started_at

        processed = stats["processed"]
        successful = stats["successful"]
        failed = stats["failed"]
        facts = stats["facts"]

        speed = (
            processed / (elapsed / 60)
            if elapsed > 0 else 0
        )

        remaining = total - processed
        eta_seconds = (
            remaining / (speed / 60)
            if speed > 0 else 0
        )

        logging.info(
            "PROGRESS: %d/%d | Success: %d | Failed: %d | "
            "Facts: %d | Speed: %.2f jobs/min | ETA: %s",
            processed,
            total,
            successful,
            failed,
            facts,
            speed,
            format_duration(eta_seconds),
        )

SYSTEM_PROMPT = """
You are a precise recruitment data extraction system.

Extract at most 15 distinct facts from the supplied job description.

Use ONLY these categories:
- technical_skill
- experience
- language
- location
- work_authorisation
- contract
- education

CATEGORY GUIDANCE:

technical_skill:
Programming languages, operating systems, tools, platforms,
frameworks, infrastructure, technologies and technical methods.

experience:
Explicit years of experience, professional background,
seniority and relevant domain experience.

language:
Languages explicitly required or preferred and stated proficiency.

location:
Workplace location, remote, hybrid, onsite and geographic
work arrangements. Do not infer transport accessibility.

work_authorisation:
Explicit work permit, visa, residency, sponsorship or
right-to-work requirements. Do not infer requirements from
the employer's location or nationality.

contract:
Permanent, fixed-term, temporary, freelance, part-time,
full-time and explicitly stated contract duration.

education:
Explicit degrees, academic qualifications and educational
requirements.

STRICT RULES:

- Extract only information explicitly supported by the text.
- Do not invent requirements, technologies or qualifications.
- Do not turn ordinary job responsibilities into requirements.
- Do not extract responsibilities as a separate category.
- Do not infer a work permit requirement if none is stated.
- Do not infer language requirements from the language of the
  job advertisement.
- Do not infer workplace arrangements from the company address.
- Do not infer public transport connections or travel times.
- Avoid duplicate facts.
- Keep values concise and specific.
- Evidence must be an exact excerpt from the description,
  with no more than 15 words.
- Never use company names or listing metadata as evidence.
- If the description does not explicitly mention a fact,
  do not extract it.
- Use confidence from 0.0 to 1.0.
- Use importance exactly as follows:
  must_have: explicitly mandatory or required.
  preferred: explicitly preferred, desirable or advantageous.
  unspecified: importance is not clearly stated.
- Do not classify a fact as must_have merely because it appears
  in the job description.

Return valid JSON only, in this structure:

{
  "facts": [
    {
      "category": "technical_skill",
      "value": "Linux",
      "importance": "must_have",
      "confidence": 0.98,
      "evidence": "Strong Linux administration experience required"
    }
  ]
}

If no supported facts exist, return:
{"facts": []}

Do not return Markdown or explanations.
"""


def connect_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    columns = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(parser_runs)")
    }

    if "parser_version" not in columns:
        conn.close()
        raise RuntimeError(
            "parser_runs.parser_version is missing. "
            "Run the database migration first."
        )

    return conn


def validate_fact(fact, source_text):
    if not isinstance(fact, dict):
        return None

    category = str(fact.get("category", "")).strip().lower()
    value = str(fact.get("value", "")).strip()
    evidence = str(fact.get("evidence", "")).strip()
    importance = str(
        fact.get("importance", "unspecified")
    ).strip().lower()

    if category not in ALLOWED_CATEGORIES:
        return None

    if importance not in ALLOWED_IMPORTANCE:
        return None

    if not value or not evidence:
        return None

    if len(evidence.split()) > MAX_EVIDENCE_WORDS:
        return None

    def normalize_text(text):
        return " ".join(str(text).casefold().split())

    evidence_normalized = normalize_text(evidence)
    source_normalized = normalize_text(source_text)

    if evidence_normalized not in source_normalized:
        logging.warning(
            "Rejected unsupported evidence: %s | %s",
            value,
            evidence,
        )
        return None

    if category == "language":
        language_terms = (
            "français", "francais", "anglais", "english",
            "allemand", "german", "luxembourgeois",
            "luxembourgish", "néerlandais", "neerlandais",
            "dutch", "portugais", "portuguese",
        )
        requirement_terms = (
            "langue", "language", "required", "requis",
            "requise", "obligatoire", "maîtrise", "maitrise",
            "courant", "fluent", "proficiency", "niveau",
            "oral", "écrit", "ecrit", "spoken", "written",
        )

        has_language = any(
            term in evidence_normalized for term in language_terms
        )
        has_requirement = any(
            term in evidence_normalized for term in requirement_terms
        )

        if not (has_language and has_requirement):
            logging.warning(
                "Rejected language fact without explicit evidence: %s",
                value,
            )
            return None

    if category == "work_authorisation":
        authorisation_terms = (
            "visa", "sponsor", "sponsorship",
            "work permit", "work authorization",
            "work authorisation", "right to work",
            "eligible to work", "permis de travail",
            "autorisation de travail", "titre de séjour",
            "autorisation de séjour",
        )

        if not any(
            term in evidence_normalized
            for term in authorisation_terms
        ):
            logging.warning(
                "Rejected work authorisation fact without explicit evidence: %s",
                value,
            )
            return None

    try:
        confidence = float(fact.get("confidence", 0.5))
    except (ValueError, TypeError):
        return None

    if not 0 <= confidence <= 1:
        return None

    normalized_value = " ".join(value.casefold().split())

    return {
        "category": category,
        "value": value,
        "normalized_value": normalized_value,
        "importance": importance,
        "confidence": confidence,
        "evidence": evidence,
    }


def validate_facts(raw_facts, source_text):
    """Validate and deduplicate facts before database insertion."""

    validated = []
    seen = set()

    for raw_fact in raw_facts:
        fact = validate_fact(raw_fact, source_text)

        if fact is None:
            continue

        key = (
            fact["category"],
            fact["normalized_value"],
        )

        if key in seen:
            continue

        seen.add(key)
        validated.append(fact)

        if len(validated) >= MAX_FACTS:
            break

    return validated


def save_facts(conn, job_id, facts):
    now = datetime.now(timezone.utc).isoformat()

    for fact in facts:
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
            now,
        ))

    return len(facts)


def record_run(conn, job_id, status, facts_count=0, error=None):
    now = datetime.now(timezone.utc).isoformat()

    conn.execute("""
        INSERT INTO parser_runs (
            job_id,
            model,
            status,
            facts_count,
            error,
            created_at,
            parser_version
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        job_id,
        MODEL_NAME,
        status,
        facts_count,
        error,
        now,
        PARSER_VERSION,
    ))


def process_job(conn, job):
    job_id = job["id"]

    logging.info(
        "Analyzing job #%s: %s | %s",
        job_id,
        job["title"],
        job["company"],
    )

    description = job["description"]

    if not description or not description.strip():
        raise ValueError("Job description is empty")

    user_prompt = f"""
Job title: {job['title']}
Company: {job['company'] or 'Unknown'}

Job description:
{description[:MAX_DESCRIPTION_LENGTH]}

Extract facts only from the job description above.
Evidence must be an exact excerpt from that description.
Do not infer language, contract or work-authorisation
requirements. Return JSON only.
"""

    result = chat_json(
        SYSTEM_PROMPT,
        user_prompt,
        max_tokens=3072,
    )

    raw_facts = result.get("facts")

    if not isinstance(raw_facts, list):
        raise ValueError("Invalid or missing facts array")

    facts = validate_facts(
        raw_facts,
        description[:MAX_DESCRIPTION_LENGTH],
    )

    if raw_facts and not facts:
        raise ValueError(
            "Model returned facts, but none passed validation; "
            "existing facts preserved"
        )

    conn.execute(
        "DELETE FROM job_facts "
        "WHERE job_id = ? AND extraction_method = 'ai'",
        (job_id,),
    )

    saved = save_facts(conn, job_id, facts)

    record_run(
        conn,
        job_id,
        status="success",
        facts_count=saved,
    )

    conn.commit()

    logging.info(
        "Job #%s completed: %d valid facts",
        job_id,
        saved,
    )

    return saved


def select_jobs(conn, args):
    base_query = """
        SELECT id, title, company, location, description
        FROM jobs
        WHERE description IS NOT NULL
          AND TRIM(description) != ''
    """

    params = []

    if args.job_id is not None:
        base_query += " AND id = ?"
        params.append(args.job_id)

    if args.force:
        pass

    elif args.retry_errors:
        base_query += """
            AND (
                SELECT p.status
                FROM parser_runs p
                WHERE p.job_id = jobs.id
                  AND p.parser_version = ?
                ORDER BY p.id DESC
                LIMIT 1
            ) = 'error'
        """
        params.append(PARSER_VERSION)

    else:
        base_query += """
            AND NOT EXISTS (
                SELECT 1
                FROM parser_runs p
                WHERE p.job_id = jobs.id
                  AND p.parser_version = ?
            )
        """
        params.append(PARSER_VERSION)

    base_query += " ORDER BY id"

    if args.job_id is None:
        base_query += " LIMIT ?"
        params.append(args.limit)

    return conn.execute(base_query, params).fetchall()


def main():
    configure_logging()

    parser = argparse.ArgumentParser(
        description="AI-powered job description parser"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=5,
        help="Maximum number of jobs to process",
    )

    parser.add_argument(
        "--job-id",
        type=int,
        help="Process a specific internal database job ID",
    )

    group = parser.add_mutually_exclusive_group()

    group.add_argument(
        "--retry-errors",
        action="store_true",
        help="Retry jobs whose latest parser run failed",
    )

    group.add_argument(
        "--force",
        action="store_true",
        help="Process jobs even if they already have a parser run",
    )

    args = parser.parse_args()

    if args.limit < 1:
        parser.error("--limit must be at least 1")

    started_at = time.monotonic()
    start_timestamp = datetime.now().astimezone()

    stats = {
        "processed": 0,
        "successful": 0,
        "failed": 0,
        "facts": 0,
    }

    stop_event = threading.Event()
    monitor_thread = None
    conn = None
    total = 0

    logging.info("=" * 55)
    logging.info("JOB AGENT AI PARSER STARTED")
    logging.info("Start time:     %s", start_timestamp.isoformat())
    logging.info("Parser version: %s", PARSER_VERSION)
    logging.info("LLM model:      %s", MODEL_NAME)
    logging.info("Database:       %s", DB_PATH)
    logging.info("Arguments:      %s", vars(args))
    logging.info("Log file:       %s", LOG_FILE)
    logging.info("=" * 55)

    try:
        conn = connect_db()
        jobs = select_jobs(conn, args)

        total = len(jobs)

        logging.info("Jobs selected: %d", total)

        if total > 0:
            monitor_thread = threading.Thread(
                target=statistics_monitor,
                args=(
                    stats,
                    total,
                    started_at,
                    stop_event,
                ),
                name="parser-statistics-monitor",
                daemon=True,
            )

            monitor_thread.start()

        for job in jobs:
            job_started = time.monotonic()

            try:
                saved = process_job(conn, job)

                stats["successful"] += 1
                stats["facts"] += saved

            except Exception as exc:
                conn.rollback()

                record_run(
                    conn,
                    job["id"],
                    status="error",
                    facts_count=0,
                    error=str(exc),
                )

                conn.commit()

                stats["failed"] += 1

                logging.exception(
                    "Job #%s failed",
                    job["id"],
                )

            finally:
                stats["processed"] += 1

                job_duration = (
                    time.monotonic() - job_started
                )

                logging.info(
                    "Job #%s execution duration: %s",
                    job["id"],
                    format_duration(job_duration),
                )

    finally:
        stop_event.set()

        if monitor_thread is not None:
            monitor_thread.join()

        elapsed = time.monotonic() - started_at
        end_timestamp = datetime.now().astimezone()

        logging.info("=" * 55)
        logging.info("JOB AGENT AI PARSER FINISHED")
        logging.info("Start time:       %s", start_timestamp.isoformat())
        logging.info("End time:         %s", end_timestamp.isoformat())
        logging.info("Total duration:   %s", format_duration(elapsed))
        logging.info("Jobs selected:    %d", total)
        logging.info("Jobs processed:   %d", stats["processed"])
        logging.info("Successful:       %d", stats["successful"])
        logging.info("Failed:           %d", stats["failed"])
        logging.info("Jobs not processed: %d", total - stats["processed"])
        logging.info("Facts extracted:  %d", stats["facts"])

        speed = (
            stats["processed"] / (elapsed / 60)
            if elapsed > 0 else 0
        )

        logging.info("Average speed:    %.2f jobs/min", speed)
        logging.info("Database:         %s", DB_PATH)
        logging.info("Log file:         %s", LOG_FILE)
        logging.info("=" * 55)

        if conn is not None:
            conn.close()


if __name__ == "__main__":
    main()
