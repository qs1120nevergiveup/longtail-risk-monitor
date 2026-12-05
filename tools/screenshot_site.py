#!/usr/bin/env python3
"""Screenshot https://longtail-risk-monitor.pages.dev with Playwright.

Outputs (repo top-level screenshots/):
  dashboard.png    - viewport top: header + stats + filters + first cards
  token-card.png   - close-up of the first token card (BBSOL, verdict + gates)
  methodology.png  - methodology / attribution section
  filters.png      - viewport after clicking the "不碰" filter
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://longtail-risk-monitor.pages.dev"
OUT = Path("/home/hatch/workspace/longtail-hackathon/repo/screenshots")
OUT.mkdir(parents=True, exist_ok=True)


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch(
            proxy={"server": "http://127.0.0.1:18888"},  # local CONNECT forwarder injects upstream Proxy-Authorization
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--ignore-certificate-errors",  # egress proxy does TLS interception
            ],
        )
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.goto(URL, wait_until="networkidle", timeout=60000)
        # Wait for data to render: at least one token card + gen time filled.
        page.wait_for_selector(".token-card", timeout=30000)
        page.wait_for_function(
            "document.getElementById('gen-time').textContent.trim() !== '--'",
            timeout=30000,
        )
        page.wait_for_timeout(1500)  # let layout settle
        n_cards = page.locator(".token-card").count()
        gen_time = page.locator("#gen-time").inner_text()
        print(f"cards rendered: {n_cards}, gen-time: {gen_time}")
        if n_cards == 0:
            print("ERROR: no token cards rendered")
            return 1

        # 1. dashboard: viewport top of page
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT / "dashboard.png"))
        print("saved dashboard.png")

        # 2. token card close-up: first card (BBSOL, 关注, has L1/L2/L3 gates)
        first = page.locator(".token-card").first
        first.scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        first.screenshot(path=str(OUT / "token-card.png"))
        print("saved token-card.png")

        # 3. methodology section
        meth = page.locator(".methodology")
        meth.scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        meth.screenshot(path=str(OUT / "methodology.png"))
        print("saved methodology.png")

        # 4. filters: click "不碰" filter, viewport shot of filtered list
        page.locator('.filter-btn[data-filter="不碰"]').click()
        page.wait_for_timeout(800)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(400)
        visible = page.locator(".token-card:visible").count()
        print(f"after 不碰 filter, visible cards: {visible}")
        page.screenshot(path=str(OUT / "filters.png"))
        print("saved filters.png")

        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
