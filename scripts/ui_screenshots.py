"""Capture docs/screenshots/*.png from a running UI (maintainer helper; needs `pip install playwright`
and `python -m playwright install chromium`).

Usage: b1 ui --port 8501   (in another terminal, on a workspace that has a signed case), then
       python scripts/ui_screenshots.py [http://127.0.0.1:8501]
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8501"
OUT = Path(__file__).resolve().parent.parent / "docs" / "screenshots"
# (file, sidebar page label, button to click or None)
SHOTS = [("dashboard", "Dashboard", None), ("register", "Register evidence", None), ("evidence-list", "Evidence list", None),
         ("sign-manifest", "Sign manifest", None), ("verify", "Verify", "Verify now"),
         ("custody-log", "Custody log", None), ("tamper-demo", "Tamper demo", "Run tamper demo"),
         ("reports", "Reports", "Verify and export all formats"), ("metrics", "Validation metrics", None)]

OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    page = p.chromium.launch().new_page(viewport={"width": 1400, "height": 900})
    page.goto(URL)
    page.wait_for_selector("text=B1: Digital Evidence")
    for name, label, button in SHOTS:
        page.locator("[data-testid=stSidebar] label", has_text=label).first.click()
        page.wait_for_selector(f"h2:has-text('{label}')")
        if button:
            page.get_by_role("button", name=button).click()
            page.wait_for_timeout(2500)
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / f"{name}.png"), full_page=True)
        print("saved", name)
