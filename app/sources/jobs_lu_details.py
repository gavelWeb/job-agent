import asyncio
from app.database import connect
from datetime import datetime, timezone
from pathlib import Path

from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "job_agent.db"
DELAY_SECONDS = 1.5


def now():
    return datetime.now(timezone.utc).isoformat()


def prepare_database(db_path=DB_PATH):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with connect(db_path) as conn:
        columns = {
            row[1] for row in conn.execute("PRAGMA table_info(jobs)")
        }

        if "detail_error" not in columns:
            conn.execute("ALTER TABLE jobs ADD COLUMN detail_error TEXT")

        if "details_scraped_at" not in columns:
            conn.execute("ALTER TABLE jobs ADD COLUMN details_scraped_at TEXT")


def get_jobs(db_path=DB_PATH, refresh=False):
    with connect(db_path) as conn:
        detail_filter = "" if refresh else "AND details_scraped_at IS NULL"
        return conn.execute("""
            SELECT id, external_id, title, url
            FROM jobs
            WHERE source = 'jobs.lu'
              AND url IS NOT NULL
              AND url != ''
              """ + detail_filter + """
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


def save_details(job_id, details, db_path=DB_PATH):
    with connect(db_path) as conn:
        conn.execute("""
            UPDATE jobs SET
                title = COALESCE(NULLIF(?, ''), title),
                company = COALESCE(NULLIF(?, ''), company),
                location = COALESCE(NULLIF(?, ''), location),
                payment = COALESCE(NULLIF(?, ''), payment),
                contract_type = COALESCE(NULLIF(?, ''), contract_type),
                working_hours = COALESCE(NULLIF(?, ''), working_hours),
                last_updated = COALESCE(NULLIF(?, ''), last_updated),
                description = COALESCE(NULLIF(?, ''), description),
                details_scraped_at = ?,
                detail_error = NULL,
                updated_at = ?
            WHERE id = ?
        """, (
            (details.get("title") or "").strip(),
            (details.get("company") or "").strip(),
            (details.get("location") or "").strip(),
            (details.get("payment") or "").strip(),
            (details.get("contract_type") or "").strip(),
            (details.get("working_hours") or "").strip(),
            (details.get("last_updated") or "").strip(),
            (details.get("description") or "").strip(),
            now(),
            now(),
            job_id
        ))


def save_error(job_id, error, db_path=DB_PATH):
    with connect(db_path) as conn:
        conn.execute("""
            UPDATE jobs
            SET detail_error = ?, updated_at = ?
            WHERE id = ?
        """, (str(error)[:2000], now(), job_id))


async def main(db_path=DB_PATH, refresh=False):
    db_path = Path(db_path)
    if not db_path.exists():
        raise FileNotFoundError(db_path)

    prepare_database(db_path)
    jobs = get_jobs(db_path, refresh=refresh)

    print(f"Jobs waiting for detail extraction: {len(jobs)}")
    if refresh:
        print("Refresh mode: successful records will also be fetched.")
    if not jobs:
        print("Nothing to process.")
        return

    success = 0
    failed = 0


    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        try:
            page = await browser.new_page()

            for index, job in enumerate(jobs, start=1):
                print(
                    f"[{index}/{len(jobs)}] "
                    f"{job['external_id']} - {job['title']}"
                )

                try:
                    details = await extract_details(page, job["url"])

                    if not (details.get("description") or "").strip():
                        raise ValueError("Job description was empty")

                    save_details(job["id"], details, db_path)
                    success += 1

                    print(
                        f"  OK: {details['company']} | "
                        f"{details['location']} | "
                        f"{len(details['description'])} characters"
                    )

                except Exception as exc:
                    failed += 1
                    save_error(job["id"], exc, db_path)
                    print(f"  ERROR: {exc}")

                if index < len(jobs):
                    await asyncio.sleep(DELAY_SECONDS)

        finally:
            await browser.close()


    print("\n=== EXTRACTION SUMMARY ===")
    print(f"Successful: {success}")
    print(f"Failed:     {failed}")
    print(f"Database:   {db_path}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Fetch Jobs.lu vacancy details")
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Refetch all vacancies with valid URLs, including successful records"
    )
    args = parser.parse_args()
    asyncio.run(main(refresh=args.refresh))
