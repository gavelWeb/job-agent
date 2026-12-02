cd ~/Proj/job-agent

cat > app/sources/inspect_job_detail.py <<'PY'
import asyncio
from playwright.async_api import async_playwright

URL = "https://en.jobs.lu/ApplyForJob.aspx?Id=291733"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(locale="en-GB")

        response = await page.goto(
            URL,
            wait_until="domcontentloaded",
            timeout=60000
        )

        print("HTTP:", response.status if response else "No response")
        print("PAGE TITLE:", await page.title())

        await page.wait_for_timeout(1500)

        data = await page.evaluate("""
        () => {
            const clean = value => (value || "").trim();

            return {
                title: document.title,
                h1: [...document.querySelectorAll("h1")]
                    .map(e => clean(e.innerText)),
                h2: [...document.querySelectorAll("h2")]
                    .map(e => clean(e.innerText)),
                headings: [...document.querySelectorAll("h1,h2,h3,h4")]
                    .map(e => ({
                        tag: e.tagName,
                        text: clean(e.innerText),
                        class: e.className
                    })),
                metadata: [...document.querySelectorAll("meta")]
                    .map(e => ({
                        name: e.name || e.getAttribute("property"),
                        content: e.content
                    }))
                    .filter(e => e.content),
                body_text: document.body.innerText.slice(0, 12000),
                main_html: (
                    document.querySelector("main") ||
                    document.querySelector("#content") ||
                    document.body
                ).innerHTML.slice(0, 12000)
            };
        }
        """)

        print("\\n=== HEADINGS ===")
        for heading in data["headings"]:
            print(heading)

        print("\\n=== METADATA ===")
        for item in data["metadata"]:
            print(item)

        print("\\n=== PAGE TEXT ===")
        print(data["body_text"])

        print("\\n=== MAIN HTML ===")
        print(data["main_html"])

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
PY

python -m app.sources.inspect_job_detail
