import json
from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from pestpredict.projects import inspect_input, run_project, validate_upload_name, MAX_UPLOAD_BYTES
from pestpredict.geospatial import generate_zones
from pestpredict.map_view import map_html

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "name,size", [("bad.exe", 10), ("field.tif", 0), ("field.tif", MAX_UPLOAD_BYTES + 1)]
)
def test_upload_errors(name, size):
    with pytest.raises(ValueError):
        validate_upload_name(name, size)


def test_missing_checkpoint_and_corrupt_raster(tmp_path):
    with pytest.raises(ValueError, match="checkpoint"):
        run_project("missing.png", tmp_path / "missing.pt", tmp_path / "out")
    bad = tmp_path / "broken.tif"
    bad.write_text("not a TIFF")
    with pytest.raises(ValueError, match="could not be opened"):
        inspect_input(bad, tmp_path / "out")


def test_large_header_preflight_does_not_decode_pixels(tmp_path, monkeypatch):
    path = tmp_path / "sparse.tif"
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=8000,
        height=8000,
        count=3,
        dtype="uint8",
        tiled=True,
        SPARSE_OK=True,
        transform=from_origin(1, 1, 0.1, 0.1),
    ):
        pass

    def forbidden(*args, **kwargs):
        raise AssertionError("Preflight must not read pixels")

    monkeypatch.setattr("pestpredict.preprocessing.RasterInput.read", forbidden)
    with pytest.raises(ValueError, match="interactive limit"):
        inspect_input(path, tmp_path)
    with pytest.raises(ValueError, match="disk space"):
        inspect_input(path, tmp_path, max_pixels=100_000_000, available_bytes=0)


def test_merge_rule_and_operator_status():
    mask = np.zeros((20, 20), np.uint8)
    mask[4:9, 3:7] = 1
    mask[4:9, 8:12] = 1
    transform = from_origin(500000, 4400000, 1, 1)
    base, _ = generate_zones(mask, np.ones(mask.shape, bool), transform, 32616)
    merged, summary = generate_zones(mask, np.ones(mask.shape, bool), transform, 32616, merge_distance_m=2)
    assert len(base["features"]) == 2 and len(merged["features"]) == 1
    assert summary["merge_distance_m"] == 2
    assert all(not f["properties"]["operator_approved"] for f in merged["features"])


def test_public_bundle_has_attribution_and_no_real_geography_on_scene_images():
    catalog = json.loads((ROOT / "samples/catalog.json").read_text())
    assert len(catalog) == 4
    for item in catalog:
        assert item["attribution"] and item["license"]
        with rasterio.open(ROOT / "samples" / item["input"]) as src:
            assert bool(src.crs) == item["georeferenced"]
    assert (ROOT / "samples/LICENSE-CC-BY-4.0.txt").is_file()


def test_interactive_map_is_offline_and_has_real_layers():
    folder = ROOT / "samples/predictions/synthetic-field"
    html = map_html(folder, ROOT / "samples/synthetic/reference_zones.geojson")
    assert "data:image/png;base64," in html and "pointermove" in html
    assert "https://" not in html and "http://" not in html
    assert "isPointInPath" in html and "__DATA__" not in html


def test_public_navigation_and_private_view_opt_in(monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    monkeypatch.delenv("PESTPREDICT_PRIVATE_REVIEW", raising=False)
    app = AppTest.from_file(str(ROOT / "app/streamlit_app.py")).run(timeout=30)
    assert not app.exception
    assert "Dhyan Field Demo" not in app.sidebar.radio[0].options
    for page in [
        "Field Analysis",
        "Interactive Map",
        "Treatment Zones",
        "Model Evaluation",
        "Research / About",
    ]:
        app.sidebar.radio[0].set_value(page).run(timeout=30)
        assert not app.exception, [e.value for e in app.exception]
