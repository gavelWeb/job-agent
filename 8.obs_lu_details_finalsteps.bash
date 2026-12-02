cat > app/sources/jobs_lu_details.py <<'PY'
import asyncio
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "job_agent.db"
DELAY_SECONDS = 1.5


def now():
    return datetime.now(timezone.utc).isoformat()


def prepare_database():
    with sqlite3.connect(DB_PATH) as conn:
        columns = {
            row[1] for row in conn.execute("PRAGMA table_info(jobs)")
        }

        if "detail_error" not in columns:
            conn.execute("ALTER TABLE jobs ADD COLUMN detail_error TEXT")

        if "details_scraped_at" not in columns:
            conn.execute("ALTER TABLE jobs ADD COLUMN details_scraped_at TEXT")


def get_jobs():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute("""
            SELECT id, external_id, title, url
            FROM jobs
            WHERE source = 'jobs.lu'
              AND url IS NOT NULL
              AND url != ''
              AND details_scraped_at IS NULL
            ORDER BY id
        """).fetchall()


async def extract_details(page, url):
    await page.goto(
        url,
        wait_until="domcontentloaded",
        timeout=45000
    )
    await page.wait_for_selector("h1.job-title", timeout=30000)

    return await page.evaluate("""
    () => {
        const text = el => el?.innerText?.trim() || "";

        const firstDL = document.querySelector(
            ".job-details-header .c1 dl"
        );
        const secondDL = document.querySelector(
            ".job-details-header .c2 dl"
        );

        function metadata(dl) {
            const result = {};
            if (!dl) return result;

            const children = [...dl.children];

            for (let i = 0; i < children.length; i++) {
                if (children[i].tagName === "DT") {
                    const key = text(children[i])
                        .replace(/:$/, "")
                        .toLowerCase();

                    const value = children[i + 1]?.tagName === "DD"
                        ? text(children[i + 1])
                        : "";

                    result[key] = value;
                }
            }
            return result;
        }

        const meta1 = metadata(firstDL);
        const meta2 = metadata(secondDL);

        return {
            title: text(document.querySelector("h1.job-title")),
            company: text(document.querySelector(
                ".job-details-header dd.company-name"
            )),
            location: meta1["location"] || "",
            payment: meta1["payment"] || "",
            last_updated: meta1["last updated"] || "",
            contract_type: meta2["contract type"] || "",
            working_hours: meta2["hours"] || "",
            description: text(document.querySelector(
                "div.job-html-description"
            ))
        };
    }
    """)


def save_details(job_id, details):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            UPDATE jobs SET
                title = COALESCE(NULLIF(?, ''), title),
                company = COALESCE(NULLIF(?, ''), company),
                location = COALESCE(NULLIF(?, ''), location),
                payment = ?,
                contract_type = ?,
                working_hours = ?,
                last_updated = ?,
                description = ?,
                details_scraped_at = ?,
                detail_error = NULL,
                updated_at = ?
            WHERE id = ?
        """, (
            details["title"],
            details["company"],
            details["location"],
            details["payment"],
            details["contract_type"],
            details["working_hours"],
            details["last_updated"],
            details["description"],
            now(),
            now(),
            job_id
        ))


def save_error(job_id, error):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            UPDATE jobs
            SET detail_error = ?, updated_at = ?
            WHERE id = ?
        """, (str(error)[:2000], now(), job_id))


async def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(DB_PATH)

    prepare_database()
    jobs = get_jobs()

    print(f"Jobs waiting for detail extraction: {len(jobs)}")

    if not jobs:
        print("Nothing to process.")
        return

    success = 0
    failed = 0

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        for index, job in enumerate(jobs, start=1):
            print(
                f"[{index}/{len(jobs)}] "
                f"{job['external_id']} - {job['title']}"
            )

            try:
                details = await extract_details(page, job["url"])

                if not details["description"]:
                    raise ValueError("Job description was empty")

                save_details(job["id"], details)
                success += 1

                print(
                    f"  OK: {details['company']} | "
                    f"{details['location']} | "
                    f"{len(details['description'])} characters"
                )

            except Exception as exc:
                failed += 1
                save_error(job["id"], exc)
                print(f"  ERROR: {exc}")

            if index < len(jobs):
                await asyncio.sleep(DELAY_SECONDS)

        await browser.close()

    print("\n=== EXTRACTION SUMMARY ===")
    print(f"Successful: {success}")
    print(f"Failed:     {failed}")
    print(f"Database:   {DB_PATH}")


if __name__ == "__main__":
    asyncio.run(main())
PY
