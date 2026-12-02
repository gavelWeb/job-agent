from playwright.sync_api import sync_playwright


def browser_test():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        page = browser.new_page()
        response = page.goto(
            "https://example.com",
            wait_until="domcontentloaded",
            timeout=30000
        )

        print("Browser:", browser.browser_type.name)
        print("Version:", browser.version)
        print("HTTP status:", response.status if response else "Unknown")
        print("Page title:", page.title())
        print("Page URL:", page.url)

        assert page.title() == "Example Domain"

        browser.close()

    print("PLAYWRIGHT TEST: SUCCESS")


if __name__ == "__main__":
    browser_test()
