cat > app/sources/inspect_cards.py <<'PY'
from playwright.sync_api import sync_playwright

URL = "https://en.jobs.lu/it_programming_jobs.aspx"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)

    links = page.locator(
        'a[href*="ApplyForJob.aspx?Id="]'
    )

    print("VACANCY LINKS:", links.count())

    for i in range(min(3, links.count())):
        link = links.nth(i)

        print(f"\n{'=' * 60}")
        print("VACANCY:", link.inner_text().strip())

        for level in range(1, 5):
            html = link.locator(
                f"xpath=ancestor::*[{level}]"
            ).evaluate("(el) => el.outerHTML")

            print(f"\nANCESTOR LEVEL {level}:")
            print(html[:2500])

    browser.close()
PY
