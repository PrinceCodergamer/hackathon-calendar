"""Intercept Commudle's API responses during a real render — capture structured hackathon JSON."""
import json

from playwright.sync_api import sync_playwright

URL = "https://www.commudle.com/hackathons"
captured = {}


def on_response(resp):
    try:
        url = resp.url
        if "/api/" not in url:
            return
        if "application/json" not in (resp.headers.get("content-type") or ""):
            return
        data = resp.json()
        captured.setdefault(url, []).append(data)
    except Exception:
        pass


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
        viewport={"width": 1280, "height": 900},
    )
    page = ctx.new_page()
    page.on("response", on_response)
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(10000)
    browser.close()

print("captured API URLs: %d" % len(captured))
for url in captured:
    print("---", url)
    data = captured[url][-1]
    if isinstance(data, dict):
        print("   top keys:", list(data.keys()))
        # find the list
        def find_list(obj, depth=0):
            if depth > 3:
                return None
            if isinstance(obj, list):
                return obj
            if isinstance(obj, dict):
                for v in obj.values():
                    r = find_list(v, depth + 1)
                    if r:
                        return r
            return None

        lst = find_list(data)
        if lst:
            print("   list len:", len(lst))
            if lst and isinstance(lst[0], dict):
                print("   item keys:", list(lst[0].keys()))
                print("   sample:", json.dumps(lst[0])[:800])

# dump everything
with open("commudle_api_capture.json", "w", encoding="utf-8") as f:
    json.dump(captured, f, ensure_ascii=False, indent=1)
print("saved capture to commudle_api_capture.json")