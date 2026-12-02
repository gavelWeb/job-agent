cd ~/Proj/job-agent

cat > app/sources/jobs_lu.py <<'PY'
import asyncio
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

from playwright.async_api import async_playwright

BASE_URL = "https://en.jobs.lu"
SEARCH_URL = f"{BASE_URL}/it_programming_jobs.aspx"

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "data"
OUTPUT_FILE = DATA_DIR / "jobs_lu_latest.json"


async def scrape_jobs():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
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

        cards = await page.locator("article.job-list-item").evaluate_all("""
            articles => articles.map(article => {
                const getText = selector =>
                    article.querySelector(selector)?.innerText.trim() || "";

                const titleLink = article.querySelector("a.job-title");

                return {
                    id: article.id.replace("job-id-", ""),
                    title: titleLink?.innerText.trim() || "",
                    url: titleLink?.href || "",
                    company: getText("a.recruiter-name"),
                    location: getText("span.location"),
                    listing_status: getText("span.date")
                };
            })
        """)

        jobs = []

        for card in cards:
            if not card["id"] or not card["title"] or not card["url"]:
                continue

            card["url"] = urljoin(BASE_URL, card["url"])
            card["source"] = "jobs.lu"
            card["scraped_at"] = datetime.now(timezone.utc).isoformat()

            jobs.append(card)

        await browser.close()

    OUTPUT_FILE.write_text(
        json.dumps(jobs, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"\n[Jobs.lu] Scraping completed")
    print(f"[Jobs.lu] Vacancies extracted: {len(jobs)}")
    print(f"[Jobs.lu] Saved to: {OUTPUT_FILE}")

    for job in jobs[:10]:
        print("-" * 60)
        print(f"ID:       {job['id']}")
        print(f"Title:    {job['title']}")
        print(f"Company:  {job['company']}")
        print(f"Location: {job['location']}")
        print(f"URL:      {job['url']}")

    return jobs


if __name__ == "__main__":
    asyncio.run(scrape_jobs())
PY
