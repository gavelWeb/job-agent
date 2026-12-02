cd ~/Proj/job-agent

cat > app/sources/inspect_detail_dom.py <<'PY'
import asyncio
from playwright.async_api import async_playwright

URL = "https://en.jobs.lu/ApplyForJob.aspx?Id=291733"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        await page.goto(URL, wait_until="domcontentloaded")
        await page.wait_for_selector("h1.job-title", timeout=30000)

        result = await page.evaluate("""
        () => {
            const heading = [...document.querySelectorAll("h2")]
                .find(e => e.innerText.trim() === "Job Description");

            const ancestors = [];
            let node = heading;

            for (let i = 0; node && i < 5; i++, node = node.parentElement) {
                ancestors.push({
                    tag: node.tagName,
                    id: node.id,
                    class: node.className,
                    html: node.outerHTML.slice(0, 10000)
                });
            }

            return {
                title: document.querySelector("h1.job-title")?.innerText.trim(),
                descriptionAncestors: ancestors,
                jobRelatedElements: [...document.querySelectorAll(
                    '[class*="job"], [id*="job"]'
                )].map(e => ({
                    tag: e.tagName,
                    id: e.id,
                    class: e.className,
                    text: e.innerText.trim().slice(0, 300)
                })).slice(0, 40)
            };
        }
        """)

        print("TITLE:", result["title"])
        print("\\n=== DESCRIPTION CONTAINER ===")

        for item in result["descriptionAncestors"]:
            print("\\nTAG:", item["tag"])
            print("ID:", item["id"])
            print("CLASS:", item["class"])
            print("HTML:", item["html"])

        print("\\n=== JOB-RELATED ELEMENTS ===")

        for item in result["jobRelatedElements"]:
            print(item)

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
PY

python -m app.sources.inspect_detail_dom
