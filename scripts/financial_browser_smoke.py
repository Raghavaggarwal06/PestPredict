"""Real-browser financial QA against loopback apps, using illustrative inputs only."""

import argparse
import csv
import json
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


def loopback(url):
    from urllib.parse import urlparse

    parsed = urlparse(url)
    if parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "localhost") or not parsed.port:
        raise ValueError("Financial browser QA requires a loopback URL with explicit port")
    return url


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", type=loopback, default="http://127.0.0.1:8502")
    parser.add_argument("--internal-url", type=loopback)
    parser.add_argument("--artifacts", type=Path, default=Path("/tmp/pestpredict-financial-qa"))
    parser.add_argument("--browser", choices=["chrome", "chromium"], default="chrome")
    args = parser.parse_args()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome" if args.browser == "chrome" else None, headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 1100})
        context.route(
            "**/*",
            lambda route: (
                route.continue_()
                if route.request.url.startswith(("http://127.0.0.1:", "http://localhost:", "data:", "blob:"))
                else route.abort()
            ),
        )
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(args.url, wait_until="networkidle")
        page.get_by_text("Farmer Savings", exact=True).click()
        expect(
            page.get_by_role("heading", name="What could targeted treatment save?", exact=True)
        ).to_be_visible()
        expect(page.get_by_text("$4,160.00", exact=True)).to_be_visible()
        expect(page.get_by_text("85.00%", exact=True)).to_be_visible()
        # Charts must be rendered in Chromium, not only present as Streamlit deltas.
        expect(page.locator('[data-testid="stVegaLiteChart"]').first).to_be_visible()
        page.screenshot(path=str(args.artifacts / "farmer_desktop.png"), full_page=True)
        page.get_by_text("$4,160.00", exact=True).scroll_into_view_if_needed()
        page.screenshot(path=str(args.artifacts / "farmer_results.png"), full_page=True)
        page.get_by_text("Export this estimate · JSON / CSV", exact=True).click()
        with page.expect_download() as download:
            page.get_by_role("button", name="Export assumptions & results (JSON)", exact=True).click()
        exported = json.loads(Path(download.value.path()).read_text())
        assert exported["results"]["savings"] == 4160
        assert exported["inputs"]["coverage"] == 0.2 and exported["context"]["label_warnings"]
        with page.expect_download() as download:
            page.get_by_role("button", name="Export calculation CSV", exact=True).click()
        rows = list(csv.reader(Path(download.value.path()).read_text().splitlines()))
        assert ["results.savings", "4160.0"] in rows
        field = page.get_by_role(
            "spinbutton", name="AI-assisted service ($ / billed acre / application)", exact=True
        )
        field.fill("40")
        field.press("Enter")
        expect(page.get_by_text("$-2,880.00", exact=True)).to_be_visible()
        field.fill("18")
        field.press("Enter")
        expect(page.get_by_text("$4,160.00", exact=True)).to_be_visible()
        page.set_viewport_size({"width": 390, "height": 844})
        collapse = page.locator('[data-testid="stSidebarCollapseButton"] button')
        if collapse.is_visible():
            collapse.click()
            expect(page.locator('[data-testid="stSidebar"]')).not_to_be_in_viewport()
        page.get_by_role(
            "heading", name="What could targeted treatment save?", exact=True
        ).scroll_into_view_if_needed()
        page.evaluate(
            "() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))"
        )
        page.screenshot(path=str(args.artifacts / "farmer_mobile.png"), full_page=True, animations="disabled")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2")
        page.set_viewport_size({"width": 1440, "height": 1100})
        expand = page.locator('[data-testid="stExpandSidebarButton"] button')
        if expand.is_visible():
            expand.click()
        page.get_by_text("Operator Economics", exact=True).click()
        expect(page.get_by_role("heading", name="Does precision service pay?", exact=True)).to_be_visible()
        expect(page.get_by_text("$9,201.00", exact=True)).to_be_visible()
        page.screenshot(path=str(args.artifacts / "operator_desktop.png"), full_page=True)
        if args.internal_url:
            page.goto(args.internal_url, wait_until="networkidle")
            expect(page.get_by_text("$624.48", exact=True)).to_be_visible()
            page.screenshot(path=str(args.artifacts / "saas_internal.png"), full_page=True)
            page.get_by_text("Data acquisition", exact=True).click()
            expect(page.get_by_text("$10,900.00", exact=True)).to_be_visible()
            expect(page.get_by_text("$5,500.00", exact=True)).to_be_visible()
            page.screenshot(path=str(args.artifacts / "acquisition_internal.png"), full_page=True)
            page.get_by_text("Reinvestment", exact=True).click()
            expect(
                page.get_by_role("heading", name="Adoption, reserves and equipment funding", exact=True)
            ).to_be_visible()
        assert not errors, errors
        assert page.locator('[data-testid="stException"]').count() == 0
        browser.close()
    result = {
        "real_browser": "Chrome/Chromium",
        "farmer_example": "passed",
        "negative_savings_edit": "passed",
        "charts_rendered": True,
        "assumption_rich_json_and_csv": "passed",
        "mobile_overflow": False,
        "operator_example": "passed",
        "internal_browser": "passed" if args.internal_url else "not requested",
        "off_machine_requests_blocked": True,
        "javascript_errors": errors,
    }
    (args.artifacts / "results.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
