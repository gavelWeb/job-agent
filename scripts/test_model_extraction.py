#!/usr/bin/env python3

import argparse
import json
import os
import re
import sqlite3
import time
import urllib.error
import urllib.request

from datetime import datetime, timezone
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.ai.job_parser import (
    DB_PATH,
    SYSTEM_PROMPT,
    MAX_DESCRIPTION_LENGTH,
    MAX_FACTS,
    validate_facts,
)
from app.ai.llama_client import parse_json_response


DEFAULT_URL = os.getenv(
    "JOB_AGENT_LLM_URL",
    "http://127.0.0.1:11437/v1/chat/completions",
)


def load_job(job_id):
    """Read a job without allowing database modifications."""

    db_uri = f"file:{DB_PATH}?mode=ro"
    conn = sqlite3.connect(db_uri, uri=True)
    conn.row_factory = sqlite3.Row

    try:
        job = conn.execute("""
            SELECT id, title, company, description
            FROM jobs
            WHERE id = ?
        """, (job_id,)).fetchone()

        if job is None:
            raise ValueError(f"Job #{job_id} not found")

        return dict(job)
    finally:
        conn.close()


def build_user_prompt(job):
    description = job["description"]

    if not description or not description.strip():
        raise ValueError("Job description is empty")

    return f"""
Job title: {job['title']}
Company: {job['company'] or 'Unknown'}

Job description:
{description[:MAX_DESCRIPTION_LENGTH]}

Extract facts only from the job description above.
Evidence must be an exact excerpt from that description.
Do not infer language, contract or work-authorisation
requirements. Return JSON only.
"""


def run_test(model, job, url, timeout):
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(job)},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.1,
        "max_tokens": 3072,
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    start = time.perf_counter()

    with urllib.request.urlopen(request, timeout=timeout) as response:
        result = json.loads(response.read().decode("utf-8"))

    elapsed = time.perf_counter() - start

    choices = result.get("choices", [])
    if not choices:
        raise ValueError("LLM response contains no choices")

    choice = choices[0]
    content = choice.get("message", {}).get("content", "")
    finish_reason = choice.get("finish_reason")

    if finish_reason == "length":
        raise ValueError("LLM response was truncated")

    parsed = parse_json_response(content)

    if not isinstance(parsed, dict):
        raise ValueError("LLM response must be a JSON object")

    raw_facts = parsed.get("facts")

    if not isinstance(raw_facts, list):
        raise ValueError("Missing or invalid facts array")

    validated = validate_facts(
        raw_facts,
        job["description"][:MAX_DESCRIPTION_LENGTH],
    )

    return {
        "requested_model": model,
        "server_model": result.get("model"),
        "finish_reason": finish_reason,
        "elapsed_seconds": round(elapsed, 2),
        "response_length": len(content),
        "raw_facts_count": len(raw_facts),
        "valid_facts_count": len(validated),
        "not_retained_count": len(raw_facts) - len(validated),
        "raw_response": content,
        "raw_facts": raw_facts,
        "validated_facts": validated,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Read-only model comparison for job extraction"
    )
    parser.add_argument("--model", required=True)
    parser.add_argument("--job-id", type=int, default=1)
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args()

    job = load_job(args.job_id)

    print("=" * 60)
    print("MODEL EXTRACTION TEST")
    print("=" * 60)
    print("Job:", job["id"], job["title"])
    print("Description length:", len(job["description"]))
    print("Model:", args.model)
    print("Endpoint:", args.url)
    print("Temperature: 0.1")
    print("Maximum tokens: 3072")
    print("Maximum validated facts:", MAX_FACTS)
    print("-" * 60)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", args.model)
    output_dir = Path("data/model_tests") / f"job_{args.job_id}"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{slug}_{timestamp}.json"

    try:
        result = run_test(args.model, job, args.url, args.timeout)

        report = {
            "timestamp_utc": timestamp,
            "job_id": job["id"],
            "job_title": job["title"],
            "description_length": len(job["description"]),
            "settings": {
                "temperature": 0.1,
                "max_tokens": 3072,
                "response_format": "json_object",
                "max_description_length": MAX_DESCRIPTION_LENGTH,
            },
            **result,
        }

        output_file.write_text(
            json.dumps(report, indent=2, ensure_ascii=False)
        )

        print("Server model:", result["server_model"])
        print("Finish reason:", result["finish_reason"])
        print("Elapsed:", result["elapsed_seconds"], "seconds")
        print("Response length:", result["response_length"])
        print("Raw facts:", result["raw_facts_count"])
        print("Valid facts:", result["valid_facts_count"])
        print("Not retained:", result["not_retained_count"])

        print("\n===== VALIDATED FACTS =====")
        for fact in result["validated_facts"]:
            print(
                f"[{fact['category']}] {fact['value']} "
                f"({fact['importance']}, {fact['confidence']})"
            )
            print("  Evidence:", fact["evidence"])

        print("\nSaved report:", output_file)

    except Exception as exc:
        error_report = {
            "timestamp_utc": timestamp,
            "job_id": job["id"],
            "job_title": job["title"],
            "requested_model": args.model,
            "error": str(exc),
        }

        output_file.write_text(
            json.dumps(error_report, indent=2, ensure_ascii=False)
        )

        print("TEST FAILED:", exc)
        print("Error report:", output_file)
        raise


if __name__ == "__main__":
    main()
