"""Browser QA for the two authorized public sites, using fresh unauthenticated contexts.

Run with --production only after publication; default checks the loopback previews.
Only curated public samples and the explicitly synthetic GIS fixture are processed.
"""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

LANDING = "https://agriguard-ai.raghavaggarwal7606.chatgpt.site/"
MVP = "https://pestpredict-team-demo.onrender.com/"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--production", action="store_true")
    parser.add_argument("--allow-pending-backlink", action="store_true")
    parser.add_argument("--output", default="/tmp/agriguard-browser-qa")
    args = parser.parse_args()
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    landing = LANDING if args.production else "http://127.0.0.1:8765/"
    mvp = MVP if args.production else "http://127.0.0.1:8502/"
    errors = []
    report = {"production": args.production, "landing": landing, "mvp": mvp}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 1000}, reduced_motion="reduce")
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        console_errors = []
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        response = page.goto(landing, wait_until="networkidle", timeout=90000)
        assert response.status == 200
        expect(page.get_by_role("heading", level=1)).to_contain_text("Spray the weeds,")
        expect(page.get_by_role("link", name="Try Our MVP").first).to_have_attribute("href", MVP)
        assert page.locator("form").count() == 0
        range_input = page.get_by_role("slider")
        range_input.focus()
        page.keyboard.press("Home")
        expect(range_input).to_have_attribute("aria-valuetext", "0% original image, 100% model overlay")
        page.keyboard.press("End")
        expect(range_input).to_have_attribute("aria-valuetext", "100% original image, 0% model overlay")
        range_input.fill("52")
        range_input.dispatch_event("input")
        for name in ("Candidate maps", "Farmer savings", "Weed detection"):
            page.get_by_role("tab", name=name).click()
            expect(page.get_by_role("tab", name=name)).to_have_attribute("aria-selected", "true")
        page.get_by_role("tab", name="Weed detection").focus()
        page.keyboard.press("ArrowRight")
        expect(page.get_by_role("tab", name="Candidate maps")).to_be_focused()
        page.get_by_role("tab", name="Weed detection").click()
        for image in page.locator("img:visible").all():
            image.scroll_into_view_if_needed()
            expect(image).to_have_js_property("complete", True)
            assert image.evaluate("img => img.naturalWidth > 0")
        # All same-origin asset/page links are fetched without credentials.
        urls = page.locator("a[href],img[src],link[href],script[src]").evaluate_all(
            "nodes => nodes.map(n => n.href || n.src).filter(Boolean)"
        )
        origin = urlsplit(landing).netloc
        for url in set(urls):
            if urlsplit(url).netloc == origin:
                result = context.request.get(url.split("#")[0])
                assert result.ok, (url, result.status)
        contacts = page.locator('a[href^="mailto:"]').evaluate_all("nodes => nodes.map(n => n.href)")
        assert any("raghavaggarwal7606@gmail.com" in url for url in contacts)
        assert any("agarw448@purdue.edu" in url for url in contacts)
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=str(output / "landing-desktop.png"), full_page=True)
        page.set_viewport_size({"width": 390, "height": 844})
        page.reload(wait_until="networkidle")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.get_by_role("button", name="Open navigation").click()
        page.get_by_role("link", name="Our progress", exact=True).click()
        expect(page.get_by_role("button", name="Open navigation")).to_have_attribute("aria-expanded", "false")
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=str(output / "landing-mobile.png"), full_page=True)
        report["landing_browser"] = "passed"
        report["landing_console_errors"] = console_errors
        assert not console_errors, console_errors
        # A second fresh context proves the MVP needs no landing-page login/session.
        app_context = browser.new_context(viewport={"width": 1440, "height": 1100})
        app = app_context.new_page()
        app.on("pageerror", lambda error: errors.append(str(error)))
        app_console_errors = []
        app.on("console", lambda msg: app_console_errors.append(msg.text) if msg.type == "error" else None)
        app.goto(mvp, wait_until="domcontentloaded", timeout=120000)
        expect(app.get_by_text("From field imagery", exact=False)).to_be_visible(timeout=120000)
        backlink = app.get_by_role("link", name="AgriGuard website", exact=True)
        report["mvp_backlink_present"] = backlink.count() == 1
        if backlink.count():
            expect(backlink).to_have_attribute("href", LANDING)
        if not args.allow_pending_backlink:
            assert report["mvp_backlink_present"]
        assert app.get_by_text("Dhyan Field Demo", exact=True).count() == 0
        assert app.get_by_text("Internal Finance", exact=True).count() == 0
        app.screenshot(path=str(output / "mvp-desktop.png"), full_page=True)
        app.get_by_role("button", name="Open analysis", exact=True).first.click()
        app.get_by_role("button", name="Run automatic analysis", exact=True).click()
        expect(app.get_by_text("Analysis complete.", exact=False)).to_be_visible(timeout=120000)
        app.screenshot(path=str(output / "mvp-analysis.png"), full_page=True)
        app.get_by_text("Dashboard", exact=True).click()
        app.get_by_role("button", name="Open synthetic field", exact=True).click()
        expect(app.frame_locator("iframe").first.locator("#map")).to_be_visible(timeout=30000)
        app.get_by_role("button", name="Refine candidate treatment zones", exact=True).click()
        app.get_by_text("Synthetic reference mask (GIS test only)", exact=True).click()
        app.get_by_role("button", name="Generate reviewable zones", exact=True).click()
        expect(app.get_by_text("Candidate zones generated.", exact=False)).to_be_visible(timeout=30000)
        with app.expect_download() as info:
            app.get_by_role("button", name="Download candidate GeoJSON", exact=True).click()
        zones = json.loads(Path(info.value.path()).read_text())
        assert len(zones["features"]) == 4
        assert all(f["properties"]["source_kind"] == "synthetic_reference" for f in zones["features"])
        app.screenshot(path=str(output / "mvp-map.png"), full_page=True)
        app.get_by_text("Farmer Savings", exact=True).click()
        expect(app.get_by_text("$4,160.00", exact=True)).to_be_visible(timeout=30000)
        fee = app.get_by_role("spinbutton", name="AI-assisted service ($ / billed acre / application)")
        fee.fill("40")
        fee.press("Enter")
        expect(app.get_by_text("$-2,880.00", exact=True)).to_be_visible(timeout=30000)
        fee.fill("18")
        fee.press("Enter")
        expect(app.get_by_text("$4,160.00", exact=True)).to_be_visible(timeout=30000)
        app.screenshot(path=str(output / "mvp-savings.png"), full_page=True)
        app.get_by_text("Operator Economics", exact=True).click()
        expect(app.get_by_text("$9,201.00", exact=True)).to_be_visible(timeout=30000)
        app.get_by_text("Model Evaluation", exact=True).click()
        expect(app.get_by_role("heading", name="Evidence, with its limits", exact=True)).to_be_visible()
        app.set_viewport_size({"width": 390, "height": 844})
        app.screenshot(path=str(output / "mvp-mobile.png"), full_page=True)
        report.update(
            {
                "mvp_inference": "passed",
                "synthetic_gis_export": "passed",
                "calculators": "passed",
                "private_navigation_hidden": True,
                "javascript_errors": errors,
                "mvp_console_errors": app_console_errors,
            }
        )
        assert not errors, errors
        assert not app_console_errors, app_console_errors
        browser.close()
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
