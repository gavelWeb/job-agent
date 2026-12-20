import argparse
import asyncio
import json
import re
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[2]
BASE_URL = "https://adem.public.lu"
JOBBOARD_URL = f"{BASE_URL}/fr/jobboard.html"

INPUT_FILE = ROOT / "data" / "adem_latest.json"
CACHE_FILE = ROOT / "data" / "adem_details_cache.jsonl"
OUTPUT_FILE = ROOT / "data" / "adem_enriched.json"

DEFAULT_CONCURRENCY = 2
DEFAULT_RETRIES = 3
REQUEST_TIMEOUT_MS = 30000


def now():
    return datetime.now(timezone.utc).isoformat()


def clean_text(value):
    """Convert HTML/text fragments to normalized plain text."""
    if not isinstance(value, str):
        return ""

    value = re.sub(r"<br\s*/?>", "\n", value, flags=re.IGNORECASE)
    value = re.sub(r"</(?:p|div|li|h[1-6])\s*>", "\n", value, flags=re.IGNORECASE)
    value = re.sub(r"<[^>]+>", " ", value)
    value = unescape(value)

    lines = [" ".join(line.split()) for line in value.splitlines()]
    return "\n".join(line for line in lines if line).strip()


def extract_description(value):
    """
    ADEM descriptions may be arrays of text blocks or nested objects.
    Preserve readable text without assuming one fixed block structure.
    """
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
    """Add the requested reference while preserving the endpoint's content ID."""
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


async def discover_offer_endpoint(page):
    await page.goto(
        JOBBOARD_URL,
        wait_until="domcontentloaded",
        timeout=45000,
    )

    config_json = await page.locator("[data-config]").first.get_attribute(
        "data-config"
    )

    if not config_json:
        raise RuntimeError("Could not find ADEM [data-config] element")

    try:
        config = json.loads(config_json)
    except json.JSONDecodeError as exc:
        raise RuntimeError("ADEM data-config is not valid JSON") from exc

    endpoint = config.get("offerEndpoint")

    if not endpoint:
        raise RuntimeError(
            "ADEM configuration does not contain offerEndpoint"
        )

    return endpoint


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
        "company": (
            detail.get("employer")
            or listing.get("company")
        ),
        "location": detail.get("commune") or listing.get("location"),
        "contract_type": contract_type,
        "working_hours": working_hours,
        "description": description,
        "requirements": json.dumps(
            requirements_data,
            ensure_ascii=False,
        ) if requirements_data else "",
        "detail_status": "complete" if description else "incomplete",
        "detail_fetched_at": now(),
        "adem_detail": detail,
    })

    return enriched


async def fetch_one(
    request,
    endpoint,
    reference,
    semaphore,
    cache_lock,
    cache_path,
    retries=DEFAULT_RETRIES,
):
    url = build_offer_url(endpoint, reference)

    async with semaphore:
        for attempt in range(1, retries + 1):
            try:
                response = await request.get(
                    url,
                    timeout=REQUEST_TIMEOUT_MS,
                )

                if response.status in (429, 500, 502, 503, 504):
                    raise RuntimeError(f"Temporary HTTP status {response.status}")

                if not response.ok:
                    raise RuntimeError(f"HTTP status {response.status}")

                detail = await response.json()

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

                async with cache_lock:
                    with Path(cache_path).open("a", encoding="utf-8") as file:
                        file.write(json.dumps(record, ensure_ascii=False) + "\n")
                        file.flush()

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

                    async with cache_lock:
                        with Path(cache_path).open("a", encoding="utf-8") as file:
                            file.write(json.dumps(record, ensure_ascii=False) + "\n")
                            file.flush()

                    return record

                await asyncio.sleep(min(2 ** attempt, 15))


def write_enriched(listings, cache, output_path=OUTPUT_FILE):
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


async def run(
    input_path=INPUT_FILE,
    cache_path=CACHE_FILE,
    output_path=OUTPUT_FILE,
    limit=None,
    concurrency=DEFAULT_CONCURRENCY,
    refresh=False,
):
    if concurrency < 1:
        raise ValueError("Concurrency must be at least 1")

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
        if limit < 1:
            raise ValueError("Limit must be at least 1")
        references = references[:limit]

    print(f"ADEM listings: {len(listings)}")
    print(f"References already cached: {len(cache)}")
    print(f"References selected for fetching: {len(references)}")
    print(f"Concurrency: {concurrency}")

    if references:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True)

            try:
                page = await browser.new_page()
                endpoint = await discover_offer_endpoint(page)

                request = await playwright.request.new_context(
                    extra_http_headers={
                        "Referer": JOBBOARD_URL,
                        "Accept": "application/json",
                    }
                )

                try:
                    semaphore = asyncio.Semaphore(concurrency)
                    cache_lock = asyncio.Lock()

                    async def process(index, reference):
                        record = await fetch_one(
                            request=request,
                            endpoint=endpoint,
                            reference=reference,
                            semaphore=semaphore,
                            cache_lock=cache_lock,
                            cache_path=cache_path,
                        )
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

                    results = await asyncio.gather(*[
                        process(index, reference)
                        for index, reference in enumerate(references, start=1)
                    ])

                    for record in results:
                        cache[record["reference"]] = record

                finally:
                    await request.dispose()

            finally:
                await browser.close()

    # Include any records already present in the append-only cache.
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


def main():
    parser = argparse.ArgumentParser(
        description="Fetch and cache ADEM vacancy details"
    )
    parser.add_argument("--limit", type=int)
    parser.add_argument("--concurrency", type=int, default=DEFAULT_CONCURRENCY)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--input", type=Path, default=INPUT_FILE)
    parser.add_argument("--cache", type=Path, default=CACHE_FILE)
    parser.add_argument("--output", type=Path, default=OUTPUT_FILE)
    args = parser.parse_args()

    asyncio.run(run(
        input_path=args.input,
        cache_path=args.cache,
        output_path=args.output,
        limit=args.limit,
        concurrency=args.concurrency,
        refresh=args.refresh,
    ))


if __name__ == "__main__":
    main()
