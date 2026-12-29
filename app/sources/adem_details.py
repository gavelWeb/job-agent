"""HTTP-only ADEM vacancy detail enrichment.

Uses the public ADEM JobBoard configuration and offer endpoint.
Does not use browser automation, authentication, or application submission.
"""

import argparse
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import (
    parse_qsl,
    urlencode,
    urljoin,
    urlsplit,
    urlunsplit,
)

import requests


ROOT = Path(__file__).resolve().parents[2]
BASE_URL = "https://adem.public.lu"
JOBBOARD_URL = f"{BASE_URL}/fr/jobboard.html"

INPUT_FILE = ROOT / "data" / "adem_latest.json"
CACHE_FILE = ROOT / "data" / "adem_details_cache.jsonl"
OUTPUT_FILE = ROOT / "data" / "adem_enriched.json"

DEFAULT_CONCURRENCY = 2
DEFAULT_RETRIES = 3
REQUEST_TIMEOUT_SECONDS = 30

RETRY_STATUSES = {429, 500, 502, 503, 504}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9",
    "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
    "Referer": JOBBOARD_URL,
}


def now():
    return datetime.now(timezone.utc).isoformat()


def create_session():
    """Create an independent requests session."""
    session = requests.Session()
    session.headers.update(HEADERS)
    return session


class ConfigParser(HTMLParser):
    """Extract the ADEM JobBoard data-config attribute."""

    def __init__(self):
        super().__init__()
        self.config = None

    def handle_starttag(self, tag, attrs):
        if self.config is not None:
            return

        for name, value in attrs:
            if name.lower() == "data-config" and value:
                try:
                    self.config = json.loads(unescape(value))
                except json.JSONDecodeError as exc:
                    raise RuntimeError(
                        "ADEM data-config is not valid JSON"
                    ) from exc
                return


def discover_offer_endpoint(session=None):
    """Discover the offer API endpoint from the public JobBoard HTML."""
    own_session = session is None
    session = session or create_session()

    try:
        response = session.get(
            JOBBOARD_URL,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()

        parser = ConfigParser()
        parser.feed(response.text)

        if not parser.config:
            raise RuntimeError(
                "Could not find ADEM [data-config] configuration"
            )

        endpoint = parser.config.get("offerEndpoint")

        if not endpoint:
            raise RuntimeError(
                "ADEM configuration does not contain offerEndpoint"
            )

        return endpoint

    finally:
        if own_session:
            session.close()


def clean_text(value):
    """Convert HTML/text fragments to normalized plain text."""
    if not isinstance(value, str):
        return ""

    value = re.sub(r"<br\s*/?>", "\n", value, flags=re.IGNORECASE)
    value = re.sub(
        r"</(?:p|div|li|h[1-6])\s*>",
        "\n",
        value,
        flags=re.IGNORECASE,
    )
    value = re.sub(r"<[^>]+>", " ", value)
    value = unescape(value)

    lines = [" ".join(line.split()) for line in value.splitlines()]
    return "\n".join(line for line in lines if line).strip()


def extract_description(value):
    """Extract readable text from nested ADEM description structures."""
    if isinstance(value, str):
        return clean_text(value)

    if isinstance(value, list):
        parts = [extract_description(item) for item in value]
        return "\n\n".join(part for part in parts if part)

    if isinstance(value, dict):
        for key in ("text", "content", "value", "html", "description"):
            if key in value:
                result = extract_description(value[key])
                if result:
                    return result

        parts = [extract_description(item) for item in value.values()]
        return "\n\n".join(part for part in parts if part)

    return ""


def load_listings(path=INPUT_FILE):
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"ADEM listings file not found: {path}")

    with path.open(encoding="utf-8") as file:
        listings = json.load(file)

    if not isinstance(listings, list):
        raise ValueError("ADEM listings JSON must contain a list")

    return listings


def load_cache(path=CACHE_FILE):
    """Load the latest cache record for each ADEM reference."""
    path = Path(path)
    records = {}

    if not path.exists():
        return records

    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                print(f"WARNING: Invalid cache line {line_number}: {exc}")
                continue

            reference = str(record.get("reference", "")).strip()
            if reference:
                records[reference] = record

    return records


def build_offer_url(endpoint, reference):
    """Add the requested reference while preserving the endpoint content ID."""
    absolute_url = urljoin(BASE_URL, endpoint)
    parts = urlsplit(absolute_url)

    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query["ref"] = str(reference)

    return urlunsplit((
        parts.scheme,
        parts.netloc,
        parts.path,
        urlencode(query),
        parts.fragment,
    ))


def map_detail(listing, detail):
    """Merge the detail response into the existing listing representation."""
    description = extract_description(detail.get("description"))

    contract = detail.get("contract") or ""
    duration = detail.get("duration") or ""
    contract_type = " / ".join(
        str(value).strip()
        for value in (contract, duration)
        if str(value).strip()
    )

    time_type = detail.get("time") or ""
    hours = detail.get("hours") or ""
    working_hours = " / ".join(
        str(value).strip()
        for value in (time_type, hours)
        if str(value).strip()
    )

    requirements_data = {
        key: detail.get(key)
        for key in (
            "languages",
            "requiredLanguages",
            "languageDetails",
            "skills",
            "licences",
            "rome",
            "experience",
        )
        if detail.get(key) not in (None, "", [], {})
    }

    enriched = dict(listing)
    enriched.update({
        "title": detail.get("title") or listing.get("title"),
        "company": detail.get("employer") or listing.get("company"),
        "location": detail.get("commune") or listing.get("location"),
        "contract_type": contract_type,
        "working_hours": working_hours,
        "description": description,
        "requirements": (
            json.dumps(requirements_data, ensure_ascii=False)
            if requirements_data else ""
        ),
        "detail_status": "complete" if description else "incomplete",
        "detail_fetched_at": now(),
        "adem_detail": detail,
    })

    return enriched


def append_cache_record(cache_path, record, cache_lock):
    """Append one completed result to the JSONL cache immediately."""
    cache_path = Path(cache_path)
    cache_path.parent.mkdir(parents=True, exist_ok=True)

    with cache_lock:
        with cache_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
            file.flush()


def fetch_one(
    session,
    endpoint,
    reference,
    cache_lock,
    cache_path,
    retries=DEFAULT_RETRIES,
):
    """Fetch one vacancy detail, retry failures, and persist its result."""
    url = build_offer_url(endpoint, reference)

    for attempt in range(1, retries + 1):
        try:
            response = session.get(
                url,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )

            if response.status_code in RETRY_STATUSES:
                raise RuntimeError(
                    f"Temporary HTTP status {response.status_code}"
                )

            response.raise_for_status()

            detail = response.json()

            if not isinstance(detail, dict):
                raise ValueError("ADEM detail response is not a JSON object")

            returned_reference = str(detail.get("ref", "")).strip()

            if returned_reference != str(reference):
                raise ValueError(
                    f"Reference mismatch: requested {reference}, "
                    f"received {returned_reference or '<missing>'}"
                )

            description = extract_description(detail.get("description"))
            status = "complete" if description else "incomplete"

            record = {
                "reference": str(reference),
                "status": status,
                "fetched_at": now(),
                "attempts": attempt,
                "detail": detail,
                "error": None,
            }

            append_cache_record(cache_path, record, cache_lock)
            return record

        except Exception as exc:
            if attempt == retries:
                record = {
                    "reference": str(reference),
                    "status": "failed",
                    "fetched_at": now(),
                    "attempts": attempt,
                    "detail": None,
                    "error": str(exc)[:2000],
                }

                append_cache_record(cache_path, record, cache_lock)
                return record

            time.sleep(min(2 ** attempt, 15))


def write_enriched(listings, cache, output_path=OUTPUT_FILE):
    """Merge cached details into listings and atomically export JSON."""
    enriched = []

    for listing in listings:
        reference = str(
            listing.get("reference") or listing.get("id") or ""
        ).strip()

        cached = cache.get(reference)

        if cached and cached.get("status") in ("complete", "incomplete"):
            detail = cached.get("detail") or {}
            item = map_detail(listing, detail)
            item["detail_status"] = cached["status"]
            item["detail_fetched_at"] = cached.get("fetched_at")
        else:
            item = dict(listing)
            item["detail_status"] = (
                cached.get("status") if cached else "pending"
            )
            item["detail_error"] = (
                cached.get("error") if cached else None
            )

        enriched.append(item)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = output_path.with_suffix(output_path.suffix + ".tmp")

    with temporary_path.open("w", encoding="utf-8") as file:
        json.dump(enriched, file, ensure_ascii=False, indent=2)
        file.write("\n")

    temporary_path.replace(output_path)
    return enriched


def run(
    input_path=INPUT_FILE,
    cache_path=CACHE_FILE,
    output_path=OUTPUT_FILE,
    limit=None,
    concurrency=DEFAULT_CONCURRENCY,
    refresh=False,
):
    if concurrency < 1:
        raise ValueError("Concurrency must be at least 1")

    if limit is not None and limit < 1:
        raise ValueError("Limit must be at least 1")

    listings = load_listings(input_path)
    cache = load_cache(cache_path)

    references = []
    seen = set()

    for listing in listings:
        reference = str(
            listing.get("reference") or listing.get("id") or ""
        ).strip()

        if not reference or reference in seen:
            continue

        seen.add(reference)

        cached = cache.get(reference)
        if refresh or not cached or cached.get("status") == "failed":
            references.append(reference)

    if limit is not None:
        references = references[:limit]

    print(f"ADEM listings: {len(listings)}")
    print(f"References already cached: {len(cache)}")
    print(f"References selected for fetching: {len(references)}")
    print(f"Concurrency: {concurrency}")

    if references:
        # Discover the endpoint before creating or modifying the cache.
        endpoint = discover_offer_endpoint()
        cache_lock = threading.Lock()

        def process(index, reference):
            # Each worker gets its own Session.
            session = create_session()

            try:
                record = fetch_one(
                    session=session,
                    endpoint=endpoint,
                    reference=reference,
                    cache_lock=cache_lock,
                    cache_path=cache_path,
                )
            finally:
                session.close()

            print(
                f"[{index}/{len(references)}] "
                f"{reference}: {record['status']}"
                + (
                    f" — {record['error']}"
                    if record.get("error")
                    else ""
                )
            )

            return record

        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = {
                executor.submit(process, index, reference): reference
                for index, reference in enumerate(references, start=1)
            }

            for future in as_completed(futures):
                # Propagate unexpected worker errors instead of hiding them.
                future.result()

    # Reload the append-only cache so every persisted result is included.
    cache = load_cache(cache_path)
    enriched = write_enriched(listings, cache, output_path)

    complete = sum(
        1 for item in enriched if item.get("detail_status") == "complete"
    )
    incomplete = sum(
        1 for item in enriched if item.get("detail_status") == "incomplete"
    )
    failed = sum(
        1 for item in enriched if item.get("detail_status") == "failed"
    )
    pending = sum(
        1 for item in enriched if item.get("detail_status") == "pending"
    )

    print("\n=== ADEM DETAIL ENRICHMENT ===")
    print(f"Complete:   {complete}")
    print(f"Incomplete: {incomplete}")
    print(f"Failed:     {failed}")
    print(f"Pending:    {pending}")
    print(f"Cache:      {cache_path}")
    print(f"Output:     {output_path}")

    return enriched


def main():
    parser = argparse.ArgumentParser(
        description="Fetch and cache ADEM vacancy details over HTTP"
    )
    parser.add_argument("--limit", type=int)
    parser.add_argument(
        "--concurrency",
        type=int,
        default=DEFAULT_CONCURRENCY,
    )
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--input", type=Path, default=INPUT_FILE)
    parser.add_argument("--cache", type=Path, default=CACHE_FILE)
    parser.add_argument("--output", type=Path, default=OUTPUT_FILE)
    args = parser.parse_args()

    run(
        input_path=args.input,
        cache_path=args.cache,
        output_path=args.output,
        limit=args.limit,
        concurrency=args.concurrency,
        refresh=args.refresh,
    )


if __name__ == "__main__":
    main()
