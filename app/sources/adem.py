"""HTTP-only scraper for the public ADEM JobBoard.

Uses the public JobBoard configuration and NDJSON listing endpoint.
Does not authenticate, submit applications, or access restricted services.
The previous successful export is preserved if collection fails.
"""

import argparse
import json
import re
import time
from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import (
    parse_qsl,
    urlencode,
    urljoin,
    urlparse,
    urlsplit,
    urlunsplit,
)

import requests


BASE_URL = "https://adem.public.lu"
JOBBOARD_URL = f"{BASE_URL}/fr/jobboard.html"

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "data"
OUTPUT_FILE = DATA_DIR / "adem_latest.json"

DEFAULT_MAX_PAGES = 300
REQUEST_DELAY_SECONDS = 1.0
REQUEST_TIMEOUT_SECONDS = 30
DEFAULT_RETRIES = 3

RETRY_STATUSES = {429, 500, 502, 503, 504}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9",
    "Accept": "application/x-ndjson, application/json",
    "Referer": JOBBOARD_URL,
}

UNAVAILABLE_MESSAGES = (
    "les offres d’emploi ne peuvent pas être affichées",
    "les offres d'emploi ne peuvent pas être affichées",
    "job offers cannot be displayed",
    "please try again later",
)

REFERENCE_RE = re.compile(
    r"(?:réf(?:érence)?\.?|reference)\s*[:#]?\s*(\d{4,})",
    re.I,
)
DATE_RE = re.compile(r"\b(\d{2}/\d{2}/\d{4})\b")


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


def create_session():
    """Create an HTTP session with the headers expected by ADEM."""
    session = requests.Session()
    session.headers.update(HEADERS)
    return session


def is_unavailable(page_text):
    text = " ".join((page_text or "").lower().split())
    return any(message in text for message in UNAVAILABLE_MESSAGES)


def discover_listing_config(session=None):
    """Retrieve the public JobBoard configuration."""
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

        config = parser.config

        if not config.get("endpoint"):
            raise RuntimeError(
                "ADEM configuration does not contain listing endpoint"
            )

        if not config.get("detailUrl"):
            raise RuntimeError(
                "ADEM configuration does not contain detailUrl"
            )

        return config

    finally:
        if own_session:
            session.close()


def build_detail_url(detail_url, reference):
    """Build a vacancy URL while preserving existing query parameters."""
    absolute_url = urljoin(BASE_URL, detail_url)
    parts = urlsplit(absolute_url)

    query = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if key != "ref"
    ]
    query.append(("ref", str(reference)))

    return urlunsplit((
        parts.scheme,
        parts.netloc,
        parts.path,
        urlencode(query),
        parts.fragment,
    ))


def normalize_job(card, scraped_at=None):
    """Normalize an ADEM API item and enforce stable vacancy identity."""
    reference = str(card.get("reference") or "").strip()
    url = str(card.get("url") or "").strip()
    title = str(card.get("title") or "").strip()

    if not title or not (reference or url):
        return None

    external_id = reference or urlparse(url).path.rstrip("/").split("/")[-1]

    if not external_id:
        return None

    return {
        "id": external_id,
        "title": title,
        "company": str(card.get("company") or "").strip(),
        "location": str(card.get("location") or "").strip(),
        "url": urljoin(BASE_URL, url) if url else JOBBOARD_URL,
        "reference": reference,
        "sector": str(card.get("sector") or "").strip(),
        "publication_date": str(
            card.get("publication_date") or ""
        ).strip(),
        "source": "adem",
        "scraped_at": scraped_at or datetime.now(timezone.utc).isoformat(),
    }


def parse_listing_response(response):
    """Parse and validate the ADEM NDJSON listing response."""
    records = []

    for line_number, line in enumerate(response.text.splitlines(), start=1):
        if not line.strip():
            continue

        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                f"Invalid ADEM NDJSON at line {line_number}"
            ) from exc

        if not isinstance(record, dict):
            raise RuntimeError(
                f"Unexpected ADEM record at line {line_number}"
            )

        records.append(record)

    metadata = next(
        (record for record in records if record.get("type") == "meta"),
        None,
    )
    items_record = next(
        (record for record in records if record.get("type") == "items"),
        None,
    )

    if items_record is None:
        raise RuntimeError("ADEM response contains no items record")

    items = items_record.get("items")

    if not isinstance(items, list):
        raise RuntimeError("ADEM items field is not a list")

    if metadata is not None:
        return metadata, items

    return {}, items


def fetch_page(session, endpoint, page_number):
    """Fetch one listing page, retrying temporary HTTP failures."""
    url = urljoin(BASE_URL, endpoint)
    last_error = None

    for attempt in range(1, DEFAULT_RETRIES + 1):
        try:
            response = session.get(
                url,
                params={"page": page_number},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )

            if response.status_code == 404:
                return None

            if response.status_code in RETRY_STATUSES:
                raise RuntimeError(
                    f"Temporary ADEM HTTP status {response.status_code}"
                )

            response.raise_for_status()

            if is_unavailable(response.text):
                raise RuntimeError(
                    "ADEM JobBoard reports that vacancies cannot "
                    "currently be displayed."
                )

            return parse_listing_response(response)

        except (requests.RequestException, RuntimeError) as exc:
            last_error = exc

            if attempt < DEFAULT_RETRIES:
                time.sleep(min(2 ** (attempt - 1), 15))

    raise RuntimeError(
        f"ADEM page {page_number} failed after "
        f"{DEFAULT_RETRIES} attempts: {last_error}"
    ) from last_error


def scrape_jobs(max_pages=DEFAULT_MAX_PAGES, write_output=True):
    """Collect ADEM vacancies using the public HTTP API."""
    if max_pages < 1:
        raise ValueError("max_pages must be at least 1")

    timestamp = datetime.now(timezone.utc).isoformat()
    jobs = {}
    pages_processed = 0

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    with create_session() as session:
        config = discover_listing_config(session)
        endpoint = config["endpoint"]
        detail_url = config["detailUrl"]

        for page_number in range(1, max_pages + 1):
            result = fetch_page(session, endpoint, page_number)

            if result is None:
                if pages_processed == 0:
                    raise RuntimeError(
                        "ADEM returned HTTP 404 on the first listing page"
                    )

                print(
                    f"[ADEM] Page {page_number}: HTTP 404; "
                    "end of pagination."
                )
                break

            metadata, items = result

            if not items:
                if pages_processed == 0:
                    raise RuntimeError(
                        "ADEM returned an empty first listing page."
                    )

                print(
                    f"[ADEM] Page {page_number}: empty items; "
                    "end of pagination."
                )
                break

            pages_processed += 1
            valid_items = 0

            for item in items:
                if not isinstance(item, dict):
                    continue

                reference = str(item.get("ref") or "").strip()

                raw_card = {
                    "reference": reference,
                    "title": item.get("title"),
                    "company": "",
                    "location": item.get("commune"),
                    "url": (
                        build_detail_url(detail_url, reference)
                        if reference else ""
                    ),
                    "sector": item.get("domain"),
                    "publication_date": item.get("publicationDate"),
                }

                job = normalize_job(raw_card, timestamp)

                if job:
                    jobs[job["id"]] = job
                    valid_items += 1

            print(
                f"[ADEM] Page {page_number}: "
                f"{len(items)} items, {valid_items} valid; "
                f"{len(jobs)} unique vacancies"
            )

            page_count = metadata.get("pageCount")

            if (
                isinstance(page_count, int)
                and page_count > 0
                and page_number >= page_count
            ):
                print("[ADEM] Reached API pageCount.")
                break

            if page_number < max_pages:
                time.sleep(REQUEST_DELAY_SECONDS)

    if not jobs:
        raise RuntimeError(
            "ADEM scrape completed without any valid vacancies."
        )

    vacancies = list(jobs.values())

    print("\n========== ADEM SCRAPE SUMMARY ==========")
    print(f"Pages processed: {pages_processed}")
    print(f"Unique vacancies: {len(vacancies)}")

    if write_output:
        temp_file = OUTPUT_FILE.with_suffix(".json.tmp")
        temp_file.write_text(
            json.dumps(vacancies, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        temp_file.replace(OUTPUT_FILE)
        print(f"[ADEM] Saved to: {OUTPUT_FILE}")
    else:
        print("[ADEM] DRY RUN: existing JSON was not modified.")

    return vacancies


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Scrape public ADEM JobBoard vacancies over HTTP"
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=DEFAULT_MAX_PAGES,
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    scrape_jobs(
        args.max_pages,
        write_output=not args.dry_run,
    )
