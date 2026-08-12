"""Render commudle.com/hackathons in a real headless browser and dump what appears."""
from playwright.sync_api import sync_playwright

URL = "https://www.commudle.com/hackathons"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
        viewport={"width": 1280, "height": 900},
    )
    page = ctx.new_page()
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(8000)
    html = page.content()
    with open("commudle_rendered.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("rendered bytes:", len(html))

    # Look for hackathon-looking links/text
    import re
    links = page.eval_on_selector_all("a", "els => els.map(e => e.href).filter(h => h && h.includes('/hackathons/'))")
    print("hackathon detail links:", len(links))
    for l in links[:10]:
        print("  ", l)
    cards = page.query_selector_all("[class*='hackathon']")
    print("elements with class containing 'hackathon':", len(cards))
    body_text = page.inner_text("body")
    print("--- body (first 1500 chars) ---")
    print(body_text[:1500])
    browser.close()