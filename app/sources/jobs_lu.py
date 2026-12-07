import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

from playwright.async_api import async_playwright

BASE_URL = "https://en.jobs.lu"
SEARCH_URL = f"{BASE_URL}/it_programming_jobs.aspx"

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "data"
OUTPUT_FILE = DATA_DIR / "jobs_lu_latest.json"

DEFAULT_MAX_PAGES = 50
REQUEST_DELAY_MS = 750


async def scrape_jobs(max_pages=DEFAULT_MAX_PAGES, write_output=True):
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        try:
            page = await browser.new_page(
                locale="en-GB",
                user_agent=(
                    "Mozilla/5.0 (X11; Linux x86_64) "
                    "AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36"
                ),
            )

            print(f"[Jobs.lu] Opening {SEARCH_URL}")

            response = await page.goto(
                SEARCH_URL,
                wait_until="domcontentloaded",
                timeout=60000,
            )

            if response is None or response.status != 200:
                status = response.status if response else "No response"
                raise RuntimeError(f"Jobs.lu returned HTTP {status}")

            await page.locator("article.job-list-item").first.wait_for(
                state="visible",
                timeout=30000,
            )

            result = await page.evaluate(
                """async ({maxPages, requestDelay}) => {
                    const parseCards = doc => {
                        return [...doc.querySelectorAll(
                            'article.job-list-item'
                        )].map(article => {
                            const getText = selector =>
                                article.querySelector(selector)
                                    ?.innerText.trim() || "";

                            const titleLink =
                                article.querySelector("a.job-title");

                            const rawId = article.id || "";
                            const id = rawId.replace("job-id-", "");

                            const rawUrl = titleLink?.getAttribute("href") || "";

                            return {
                                id,
                                title: titleLink?.innerText.trim() || "",
                                url: rawUrl
                                    ? new URL(rawUrl, location.origin).href
                                    : "",
                                company: getText("a.recruiter-name"),
                                location: getText("span.location"),
                                listing_status: getText("span.date")
                            };
                        });
                    };

                    const jobs = new Map();
                    const pages = [];

                    const addCards = (cards, pageNumber) => {
                        let added = 0;

                        for (const card of cards) {
                            if (
                                !card.id ||
                                !card.title ||
                                !card.url ||
                                jobs.has(card.id)
                            ) {
                                continue;
                            }

                            jobs.set(card.id, card);
                            added++;
                        }

                        pages.push({
                            page: pageNumber,
                            cards: cards.length,
                            newJobs: added
                        });

                        return added;
                    };

                    // Process the initial page.
                    const initialCards = parseCards(document);
                    addCards(initialCards, 1);

                    const form = document.querySelector(
                        '#ShowMoreResults'
                    )?.closest('form');

                    if (!form) {
                        return {
                            jobs: [...jobs.values()],
                            pages,
                            truncated: false,
                            reason: "Search form not found"
                        };
                    }

                    // Reuse the site's actual search parameters.
                    const params = new URLSearchParams(
                        [...new FormData(form).entries()].map(
                            ([key, value]) => [key, String(value)]
                        )
                    );

                    let nextPage = Number(
                        document.querySelector('#ShowMoreResults')
                            ?.dataset.nextPage || 0
                    );

                    let truncated = false;
                    let reason = "No further pages";

                    while (nextPage > 0) {
                        if (pages.length >= maxPages) {
                            truncated = true;
                            reason = "Maximum page limit reached";
                            break;
                        }

                        await new Promise(resolve =>
                            setTimeout(resolve, requestDelay)
                        );

                        params.set("page", String(nextPage));

                        const url =
                            window.Settings.JobSearch.Get +
                            "?" + params.toString();

                        console.log(
                            `[Jobs.lu] Fetching page ${nextPage}`
                        );

                        const response = await fetch(url, {
                            method: "GET",
                            credentials: "same-origin",
                            headers: {
                                "X-Requested-With": "XMLHttpRequest"
                            }
                        });

                        if (!response.ok) {
                            throw new Error(
                                `Page ${nextPage}: HTTP ${response.status}`
                            );
                        }

                        const html = await response.text();

                        const doc = new DOMParser().parseFromString(
                            html,
                            "text/html"
                        );

                        const cards = parseCards(doc);

                        if (cards.length === 0) {
                            throw new Error(
                                `Page ${nextPage} returned no job cards`
                            );
                        }

                        const added = addCards(cards, nextPage);

                        console.log(
                            `[Jobs.lu] Page ${nextPage}: ` +
                            `${cards.length} cards, ${added} new`
                        );

                        if (added === 0) {
                            reason = "No new job IDs found";
                            break;
                        }

                        const nextButton = doc.querySelector(
                            '#ShowMoreResults'
                        );

                        nextPage = Number(
                            nextButton?.dataset.nextPage || 0
                        );
                    }

                    return {
                        jobs: [...jobs.values()],
                        pages,
                        truncated,
                        reason
                    };
                }""",
                {
                    "maxPages": max_pages,
                    "requestDelay": REQUEST_DELAY_MS,
                },
            )

        finally:
            await browser.close()

    if result["truncated"]:
        raise RuntimeError(
            f"[Jobs.lu] Incomplete scrape: {result['reason']}. "
            "Increase --max-pages and retry."
        )

    jobs = result["jobs"]
    timestamp = datetime.now(timezone.utc).isoformat()

    for job in jobs:
        job["url"] = urljoin(BASE_URL, job["url"])
        job["source"] = "jobs.lu"
        job["scraped_at"] = timestamp

    print("\n========== JOBS.LU SCRAPE SUMMARY ==========")

    for page_info in result["pages"]:
        print(
            f"Page {page_info['page']}: "
            f"{page_info['cards']} cards, "
            f"{page_info['newJobs']} new jobs"
        )

    print("--------------------------------------------")
    print(f"Pages processed: {len(result['pages'])}")
    print(f"Unique vacancies: {len(jobs)}")
    print(f"Stop reason: {result['reason']}")

    if write_output:
        # Write to a temporary file first. The existing JSON is only
        # replaced after the complete scrape succeeds.
        temp_file = OUTPUT_FILE.with_suffix(".json.tmp")

        temp_file.write_text(
            json.dumps(jobs, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        temp_file.replace(OUTPUT_FILE)

        print(f"[Jobs.lu] Saved to: {OUTPUT_FILE}")
    else:
        print("[Jobs.lu] DRY RUN: existing JSON was not modified.")

    for job in jobs[:10]:
        print("-" * 60)
        print(f"ID:       {job['id']}")
        print(f"Title:    {job['title']}")
        print(f"Company:  {job['company']}")
        print(f"Location: {job['location']}")
        print(f"URL:      {job['url']}")

    return jobs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Scrape all IT programming vacancies from Jobs.lu"
    )

    parser.add_argument(
        "--max-pages",
        type=int,
        default=DEFAULT_MAX_PAGES,
        help="Maximum number of pages to retrieve",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Retrieve and count jobs without modifying the JSON file",
    )

    args = parser.parse_args()

    asyncio.run(
        scrape_jobs(
            max_pages=args.max_pages,
            write_output=not args.dry_run,
        )
    )
