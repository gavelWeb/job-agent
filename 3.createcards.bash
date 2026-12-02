cd ~/Proj/job-agent

cat > app/sources/inspect_cards.py <<'PY'
import asyncio
from playwright.async_api import async_playwright

URL = "https://en.jobs.lu/it_programming_jobs.aspx"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        print(f"Opening: {URL}")
        response = await page.goto(
            URL,
            wait_until="domcontentloaded",
            timeout=60000
        )

        print("HTTP:", response.status if response else "No response")
        print("TITLE:", await page.title())

        await page.wait_for_timeout(2000)

        jobs = await page.locator(
            'a[href*="ApplyForJob.aspx?Id="]'
        ).evaluate_all("""
            anchors => anchors.map(a => {
                let parents = [];
                let node = a;

                for (let i = 0; i < 4 && node; i++, node = node.parentElement) {
                    parents.push({
                        tag: node.tagName,
                        class: node.className,
                        text: (node.innerText || "").trim().slice(0, 1000),
                        html: node.outerHTML.slice(0, 2500)
                    });
                }

                return {
                    title: (a.innerText || "").trim(),
                    href: a.href,
                    parents
                };
            })
        """)

        print(f"\nVACANCY LINKS FOUND: {len(jobs)}")

        for index, job in enumerate(jobs[:5], 1):
            print(f"\n{'=' * 70}")
            print(f"JOB {index}")
            print("TITLE:", job["title"])
            print("URL:", job["href"])

            for level, parent in enumerate(job["parents"]):
                print(f"\nPARENT LEVEL {level}")
                print("TAG:", parent["tag"])
                print("CLASS:", parent["class"])
                print("TEXT:", parent["text"])
                print("HTML:", parent["html"])

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
PY
