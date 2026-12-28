"""Public landing assets, attribution and two-site navigation contracts."""

import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "landing/dist"
LANDING = "https://agriguard-ai.raghavaggarwal7606.chatgpt.site/"
MVP = "https://pestpredict-team-demo.onrender.com/"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = []
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def test_all_local_links_images_and_anchor_targets_exist():
    for path in DIST.glob("*.html"):
        page = Page(path)
        ids = [attrs["id"] for _, attrs in page.tags if "id" in attrs]
        assert len(ids) == len(set(ids))
        for tag, attrs in page.tags:
            for key in ("href", "src"):
                url = attrs.get(key, "")
                parts = urlsplit(url)
                if parts.scheme or parts.netloc or not url:
                    continue
                if parts.path:
                    target = DIST / parts.path.lstrip("/")
                    assert target.exists(), (path, url)
                elif parts.fragment:
                    assert parts.fragment in ids, (path, url)
            if tag == "img":
                assert attrs.get("alt")
                with Image.open(DIST / attrs["src"].lstrip("/")) as image:
                    assert image.size == (int(attrs["width"]), int(attrs["height"]))
            if attrs.get("target") == "_blank":
                assert "noopener" in attrs.get("rel", "")


def test_real_model_assets_match_public_sources_pixel_for_pixel():
    for item in json.loads((ROOT / "landing/assets.json").read_text()):
        source = ROOT / item["source"]
        output = DIST / "assets" / item["file"]
        assert not item["source"].startswith((".private", "data/", "outputs/"))
        assert hashlib.sha256(source.read_bytes()).hexdigest() == item["source_sha256"]
        assert hashlib.sha256(output.read_bytes()).hexdigest() == item["output_sha256"]
        with Image.open(source) as original, Image.open(output) as optimized:
            assert original.convert("RGB").tobytes() == optimized.convert("RGB").tobytes()


def test_public_content_and_confirmed_contacts():
    text = (DIST / "index.html").read_text()
    assert text.count('<main id="main">') == 1
    assert 'id="hero-title"' in text and "Spray the weeds," in text
    assert MVP in text and LANDING in text
    assert "raghavaggarwal7606@gmail.com" in text and "agarw448@purdue.edu" in text
    assert "Email Sannidhi" not in text  # No owner inferred for the second address.
    assert "synthetic reference fixture" in text and "not measured" in text
    assert "within-field research" in text and "No formal institutional endorsement" in text
    assert not any(tag == "form" for tag, _ in Page(DIST / "index.html").tags)
    assert (
        "CC BY" in (DIST / "credits.html").read_text()
        or "Creative Commons Attribution" in (DIST / "credits.html").read_text()
    )
    assets = {str(path.relative_to(DIST)) for path in DIST.rglob("*") if path.is_file()}
    assert all(
        path.startswith("assets/")
        or path
        in {
            "index.html",
            "privacy.html",
            "credits.html",
            "styles.css",
            "site.js",
            "_headers",
            "sitemap.xml",
            "robots.txt",
        }
        for path in assets
    )
    assert not any(path.lower().endswith((".tif", ".pt", ".geojson", ".csv")) for path in assets)


def test_mvp_backlink_is_visible_in_public_sidebar(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("PESTPREDICT_HOSTED", "1")
    app = AppTest.from_file(str(ROOT / "app/hosted_app.py")).run(timeout=60)
    assert not app.exception
    links = app.sidebar.get("link_button")
    assert any(link.label == "AgriGuard website" and link.proto.url == LANDING for link in links)
