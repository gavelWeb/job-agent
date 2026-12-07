cd /home/n3/Proj/job-agent

python - <<'PY'
import asyncio
from playwright.async_api import async_playwright

URL = "https://en.jobs.lu/it_programming_jobs.aspx"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(locale="en-GB")

        page.on("request", lambda r: print(
            "REQUEST:", r.method, r.url
            if any(x in r.url.lower() for x in ("job", "search", "page"))
            else ""
        ))
        page.on("response", lambda r: print(
            "RESPONSE:", r.status, r.url
            if any(x in r.url.lower() for x in ("job", "search", "page"))
            else ""
        ))

        await page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        cards = page.locator("article.job-list-item")
        await cards.first.wait_for(state="visible", timeout=30000)

        print("Before click:", await cards.count())
        button = page.locator("#ShowMoreResults")
        print("Button visible:", await button.is_visible())
        print("Button HTML:", await button.evaluate("(e) => e.outerHTML"))

        if await button.is_visible():
            await button.click()
            try:
                await page.wait_for_function(
                    "() => document.querySelectorAll('article.job-list-item').length > 40",
                    timeout=15000
                )
            except Exception:
                print("No increase in card count within 15 seconds.")

        print("After click:", await cards.count())
        ids = await cards.evaluate_all("""
            els => els.map(e => e.id.replace('job-id-', ''))
        """)
        print("Last 10 IDs:", ids[-10:])
        print("Button after click:", await button.count())
        if await button.count():
            print("Button state:", await button.evaluate(
                "(e) => ({text:e.innerText, disabled:e.disabled, html:e.outerHTML})"
            ))

        await browser.close()

asyncio.run(main())
PY

