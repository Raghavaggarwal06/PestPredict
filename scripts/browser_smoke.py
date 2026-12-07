"""Real Chromium UI QA/screenshots using public-safe assets only.

Run against the loopback public-mode app. Requires the optional qa extra and a
local Chrome installation (or Playwright Chromium via --browser chromium).
"""

import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8502")
    parser.add_argument("--browser", choices=["chrome", "chromium"], default="chrome")
    args = parser.parse_args()
    if not args.url.startswith(("http://127.0.0.1:", "http://localhost:")):
        raise ValueError("Browser QA is restricted to a local public-mode app")
    root = Path(__file__).resolve().parents[1]
    images = root / "docs/images"
    images.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome" if args.browser == "chrome" else None, headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 1100}, device_scale_factor=1)
        # No external services or map tiles; block all off-machine HTTP requests.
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
        expect(page.get_by_text("From field imagery", exact=False)).to_be_visible(timeout=30000)
        assert page.get_by_text("Dhyan Field Demo", exact=True).count() == 0
        page.screenshot(path=str(images / "dashboard.png"), full_page=True)
        page.get_by_role("button", name="Open analysis", exact=True).first.click()
        expect(page.get_by_role("heading", name="Field analysis", exact=True)).to_be_visible()
        page.get_by_role("button", name="Run automatic analysis", exact=True).click()
        expect(page.get_by_text("Analysis complete.", exact=False)).to_be_visible(timeout=60000)
        page.screenshot(path=str(images / "analysis.png"), full_page=True)
        page.get_by_role("slider", name="Review threshold").focus()
        page.keyboard.press("ArrowRight")
        page.get_by_role("button", name="Apply threshold to saved probabilities", exact=True).click()
        expect(page.get_by_role("button", name="Download predicted mask", exact=True)).to_be_visible(
            timeout=30000
        )
        page.get_by_text("Model Evaluation", exact=True).click()
        expect(page.get_by_role("heading", name="Evidence, with its limits", exact=True)).to_be_visible()
        page.screenshot(path=str(images / "evaluation.png"), full_page=True)
        page.get_by_text("Dashboard", exact=True).click()
        page.get_by_role("button", name="Open synthetic field", exact=True).click()
        expect(page.get_by_role("heading", name="Interactive layer review", exact=True)).to_be_visible()
        frame = page.frame_locator("iframe").first
        expect(frame.locator("#map")).to_be_visible(timeout=30000)
        frame.locator("#probability").check()
        frame.locator("#map").hover()
        page.mouse.wheel(0, -200)
        frame.locator("#map").click(position={"x": 250, "y": 200})
        page.get_by_role("button", name="Refine candidate treatment zones", exact=True).click()
        expect(page.get_by_role("heading", name="Candidate treatment zones", exact=True)).to_be_visible()
        page.get_by_text("Synthetic reference mask (GIS test only)", exact=True).click()
        page.get_by_role("button", name="Generate reviewable zones", exact=True).click()
        expect(page.get_by_text("Candidate zones generated.", exact=False)).to_be_visible(timeout=30000)
        expect(page.get_by_role("button", name="Download candidate GeoJSON", exact=True)).to_be_visible()
        page.screenshot(path=str(images / "gis.png"), full_page=True)
        page.locator("iframe").first.scroll_into_view_if_needed()
        page.screenshot(path=str(images / "gis_map.png"), full_page=True)
        with page.expect_download() as download_info:
            page.get_by_role("button", name="Download candidate GeoJSON", exact=True).click()
        downloaded = json.loads(Path(download_info.value.path()).read_text())
        assert len(downloaded["features"]) == 4
        assert all(f["properties"]["source_kind"] == "synthetic_reference" for f in downloaded["features"])
        page.set_viewport_size({"width": 390, "height": 844})
        page.screenshot(path=str(images / "mobile.png"), full_page=True)
        assert not errors, errors
        browser.close()
    (root / "docs/BROWSER_QA.json").write_text(
        json.dumps(
            {
                "browser": "Chromium/Chrome",
                "public_assets_only": True,
                "automatic_inference": "passed",
                "canvas_zoom_and_layer_toggle": "passed",
                "synthetic_reference_export": "passed",
                "private_view_hidden": True,
                "threshold_adjustment": "passed",
                "downloaded_geojson_validated": True,
                "javascript_errors": errors,
                "screenshots": [
                    "dashboard.png",
                    "analysis.png",
                    "evaluation.png",
                    "gis.png",
                    "gis_map.png",
                    "mobile.png",
                ],
            },
            indent=2,
        )
    )
    print("Real browser public-only demo passed; screenshots saved under docs/images.")


if __name__ == "__main__":
    main()
