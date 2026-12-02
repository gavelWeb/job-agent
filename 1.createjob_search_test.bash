mkdir -p app/sources

cat > app/sources/inspect_jobs_lu.py <<'PY'
from playwright.sync_api import sync_playwright
import json

URL = "https://en.jobs.lu/it_programming_jobs.aspx"

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        print(f"Opening: {URL}")

        response = page.goto(
            URL,
            wait_until="domcontentloaded",
            timeout=60000
        )

        page.wait_for_timeout(3000)

        print("\nHTTP STATUS:", response.status if response else "Unknown")
        print("PAGE TITLE:", page.title())

        headings = page.locator("h1").all_text_contents()
        print("\nHEADINGS:")
        for heading in headings:
            print("-", heading.strip())

        # Inspect visible job links and their surrounding text
        jobs = page.locator("a[href]").evaluate_all("""
            elements => elements
                .filter(a => a.innerText.trim().length > 3)
                .map(a => ({
                    title: a.innerText.trim(),
                    href: a.href,
                    parent: a.parentElement?.parentElement?.innerText
                        ?.trim().slice(0, 350) || ""
                }))
                .filter(a =>
                    a.href.includes("jobs.lu") &&
                    a.title.length < 180
                )
        """)

        print("\nDISCOVERED LINKS:", len(jobs))

        for index, job in enumerate(jobs[:40], 1):
            print(f"\n--- JOB LINK {index} ---")
            print(json.dumps(job, indent=2, ensure_ascii=False))

        browser.close()

if __name__ == "__main__":
    main()
PY
