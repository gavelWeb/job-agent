"""Public ADEM JobBoard scraper.

The scraper deliberately uses the public candidate-facing JobBoard only. It
does not authenticate, submit applications, or access restricted candidate
services. If ADEM temporarily disables vacancy display or changes its page
layout, it fails without replacing the last successful JSON export.
"""
import argparse
import asyncio
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

from playwright.async_api import async_playwright

BASE_URL = "https://adem.public.lu"
JOBBOARD_URL = f"{BASE_URL}/fr/jobboard.html"
PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "data"
OUTPUT_FILE = DATA_DIR / "adem_latest.json"
DEFAULT_MAX_PAGES = 100
REQUEST_DELAY_SECONDS = 1.0

UNAVAILABLE_MESSAGES = (
    "les offres d’emploi ne peuvent pas être affichées",
    "les offres d'emploi ne peuvent pas être affichées",
    "job offers cannot be displayed",
    "please try again later",
)
REFERENCE_RE = re.compile(r"(?:réf(?:érence)?\.?|reference)\s*[:#]?\s*(\d{4,})", re.I)
DATE_RE = re.compile(r"\b(\d{2}/\d{2}/\d{4})\b")


def is_unavailable(page_text):
    text = " ".join((page_text or "").lower().split())
    return any(message in text for message in UNAVAILABLE_MESSAGES)


def normalize_job(card, scraped_at=None):
    """Normalize a DOM-extracted card and enforce a stable ADEM identity."""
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
        "publication_date": str(card.get("publication_date") or "").strip(),
        "source": "adem",
        "scraped_at": scraped_at or datetime.now(timezone.utc).isoformat(),
    }


async def extract_page(page):
    return await page.evaluate(
        """() => {
            const clean = value => (value || '').replace(/\\s+/g, ' ').trim();
            const links = [...document.querySelectorAll('a[href]')];
            const cards = [];
            const seen = new Set();

            for (const link of links) {
                const title = clean(link.innerText);
                const href = link.href;
                if (!title || title.length < 5 || !href ||
                    !href.startsWith(location.origin) ||
                    href === location.href || href.includes('#')) continue;

                let node = link;
                let card = null;
                for (let depth = 0; depth < 7 && node; depth++, node = node.parentElement) {
                    const text = clean(node.innerText);
                    if (/(?:Réf(?:érence)?\\.?|Reference)\\s*[:#]?\\s*\\d{4,}/i.test(text)) {
                        card = node;
                        break;
                    }
                }
                if (!card) continue;

                const text = clean(card.innerText);
                const ref = text.match(/(?:Réf(?:érence)?\\.?|Reference)\\s*[:#]?\\s*(\\d{4,})/i)?.[1] || '';
                const key = ref || href;
                if (seen.has(key)) continue;
                seen.add(key);

                const lines = (card.innerText || '').split(/\\n+/).map(clean).filter(Boolean);
                const withoutTitle = lines.filter(line => line !== title);
                const date = text.match(/\\b\\d{2}\\/\\d{2}\\/\\d{4}\\b/)?.[0] || '';
                const companyLine = withoutTitle.find(line =>
                    /(?:employeur|entreprise)\\s*[:：]/i.test(line));
                const locationLine = withoutTitle.find(line =>
                    /(?:commune|lieu|localité)\\s*[:：]/i.test(line));
                const sectorLine = withoutTitle.find(line =>
                    /(?:domaine|secteur)\\s*[:：]/i.test(line));

                cards.push({
                    title,
                    url: href,
                    reference: ref,
                    company: companyLine ? companyLine.replace(/^[^:：]+[:：]\\s*/, '') : '',
                    location: locationLine ? locationLine.replace(/^[^:：]+[:：]\\s*/, '') : '',
                    sector: sectorLine ? sectorLine.replace(/^[^:：]+[:：]\\s*/, '') : '',
                    publication_date: date
                });
            }

            const next = [...document.querySelectorAll('a[href]')].find(a =>
                /^(suivant|next|›|»)$/i.test(clean(a.innerText)) ||
                a.rel === 'next'
            );
            return { cards, nextUrl: next?.href || '' };
        }"""
    )


async def scrape_jobs(max_pages=DEFAULT_MAX_PAGES, write_output=True):
    if max_pages < 1:
        raise ValueError("max_pages must be at least 1")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).isoformat()
    jobs = {}
    visited = set()
    pages_processed = 0
    current_url = JOBBOARD_URL

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        try:
            page = await browser.new_page(
                locale="fr-FR",
                user_agent=(
                    "Mozilla/5.0 (X11; Linux x86_64) "
                    "AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36"
                ),
            )

            while current_url and current_url not in visited and pages_processed < max_pages:
                visited.add(current_url)
                response = await page.goto(
                    current_url,
                    wait_until="domcontentloaded",
                    timeout=60000,
                )
                if response is None or response.status != 200:
                    status = response.status if response else "no response"
                    raise RuntimeError(f"ADEM JobBoard returned HTTP {status}")

                await page.locator("body").wait_for(state="visible", timeout=15000)
                page_text = await page.locator("body").inner_text()
                if is_unavailable(page_text):
                    raise RuntimeError(
                        "ADEM JobBoard currently reports that vacancies cannot "
                        "be displayed. Existing export was left unchanged."
                    )

                result = await extract_page(page)
                if not result["cards"]:
                    raise RuntimeError(
                        "No ADEM vacancy cards were detected. The page layout "
                        "may have changed; existing export was left unchanged."
                    )

                for raw_card in result["cards"]:
                    job = normalize_job(raw_card, timestamp)
                    if job:
                        jobs[job["id"]] = job

                pages_processed += 1
                print(
                    f"[ADEM] Page {pages_processed}: "
                    f"{len(result['cards'])} cards; "
                    f"{len(jobs)} unique vacancies"
                )
                next_url = result.get("nextUrl")
                current_url = (
                    next_url
                    if next_url and urlparse(next_url).netloc.endswith("adem.public.lu")
                    else ""
                )
                if current_url and current_url not in visited:
                    await asyncio.sleep(REQUEST_DELAY_SECONDS)
        finally:
            await browser.close()

    if not jobs:
        raise RuntimeError("ADEM scrape completed without any valid vacancies.")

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
    parser = argparse.ArgumentParser(description="Scrape public ADEM JobBoard vacancies")
    parser.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    asyncio.run(scrape_jobs(args.max_pages, write_output=not args.dry_run))
