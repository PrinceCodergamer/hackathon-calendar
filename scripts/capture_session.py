"""Capture a logged-in session for one platform without ever handling the password.

Usage:
  uv run python scripts/capture_session.py --source unstop
  uv run python scripts/capture_session.py --source devpost

Opens a REAL, visible browser pointing at the platform. You log in yourself (typing
your own credentials / doing 2FA) — this script never sees or stores the password.
When you see your logged-in dashboard, press Enter in the terminal, and the browser's
session cookies are saved to data/sessions/<source>.json (gitignored).
"""
import argparse

from hackathon_calendar.sources.registration import SESSIONS_DIR, _REG_PAGE


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture a logged-in session for a source.")
    parser.add_argument("--source", required=True, choices=sorted(_REG_PAGE))
    parser.add_argument(
        "--head-url", default=None,
        help="Page the browser will open (default: the platform's registered-hackathons page).",
    )
    args = parser.parse_args()
    source = args.source
    dest = SESSIONS_DIR / f"{source}.json"

    print("=" * 64)
    print(f"Open a browser for {source}. Log in YOURSELF in the window that appears.")
    print("This script never reads your password — it only saves the *session* cookies")
    print("after you've logged in. The saved session lets the bot read your")
    print("'my registered hackathons' page later.")
    print("=" * 64)

    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=False,
            slow_mo=80,
            args=["--start-maximized"],
        )
        context = browser.new_context(viewport=None)
        page = context.new_page()
        if args.head_url:
            url = args.head_url
        elif source == "unstop":
            url = "https://www.unstop.com/login"
        else:
            url = _REG_PAGE[source]
        page.goto(url, wait_until="domcontentloaded", timeout=120000)
        print(f"Opened: {url}")
        input(">>> Once you're logged in and can see YOUR hackathons/account, press Enter to save session...")
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        context.storage_state(path=str(dest))
        print(f"\nSaved session to {dest} ({dest.stat().st_size} bytes).")
        print("You can close the browser now. Next: run sync_registrations.py or /sync in the bot.")
        browser.close()


if __name__ == "__main__":
    main()