from concurrent.futures import ThreadPoolExecutor
import base64
import json
from pathlib import Path
import re

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
import yaml

from pestpredict.hosting import analysis_slot, hosted_job, output_directory, clear_session
from pestpredict.projects import inspect_input, run_project, validate_upload_name
from pestpredict.geospatial import polygonize
from pestpredict.map_view import map_html
from pestpredict.projects import preview_probability

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def hosted(monkeypatch):
    monkeypatch.setenv("PESTPREDICT_HOSTED", "1")


def test_hosted_limits_reject_before_pixel_decoding(hosted, tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="20 MiB"):
        validate_upload_name("field.tif", 21 * 1024 * 1024)
    path = tmp_path / "oversized.tif"
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=1100,
        height=1100,
        count=3,
        dtype="uint8",
        SPARSE_OK=True,
        transform=from_origin(1, 1, 0.1, 0.1),
    ):
        pass

    def forbidden(*args, **kwargs):
        raise AssertionError("Rejected cloud jobs must not decode pixels")

    monkeypatch.setattr("pestpredict.preprocessing.RasterInput.read", forbidden)
    with pytest.raises(ValueError, match="360,000"):
        inspect_input(path, tmp_path, max_pixels=50_000_000)


def test_hosted_sessions_cannot_clear_each_others_files(hosted, tmp_path):
    first, second = {}, {}
    a = output_directory(first, tmp_path)
    b = output_directory(second, tmp_path)
    a.mkdir()
    b.mkdir()
    (a / "own.txt").write_text("first")
    (b / "own.txt").write_text("second")
    first["active_project"] = str(a)
    try:
        assert a.parent != b.parent
        clear_session(first)
        assert not a.exists() and "active_project" not in first
        assert (b / "own.txt").read_text() == "second"
    finally:
        clear_session(second)


def test_parallel_hosted_job_is_rejected_and_errors_release_slot(hosted):
    with analysis_slot(), ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(lambda: next_slot())
        with pytest.raises(ValueError, match="another image"):
            future.result(timeout=2)

    @hosted_job
    def failed_job():
        raise RuntimeError("fixture error")

    with pytest.raises(RuntimeError):
        failed_job()
    next_slot()  # Failure must not leave the shared server permanently busy.


def next_slot():
    with analysis_slot():
        return True


def test_hosted_fragmented_geometry_has_a_work_budget(hosted):
    yy, xx = np.indices((101, 101))
    mask = ((xx + yy) % 2).astype("uint8")
    with pytest.raises(ValueError, match="too many regions"):
        polygonize(mask, from_origin(0, 10, 1, 1))


def test_hosted_map_payload_preserves_probability_values_and_scales_preview(hosted):
    folder = ROOT / "samples/predictions/synthetic-field"
    html = map_html(folder, ROOT / "samples/synthetic/reference_zones.geojson")
    payload = json.loads(re.search(r"const D=(.*),C=document", html).group(1))
    assert payload["width"] == payload["height"] == 320
    values = np.frombuffer(base64.b64decode(payload["probabilities"]), dtype="<f4").reshape(320, 320)
    expected = preview_probability(folder, (320, 320))
    assert np.array_equal(values, np.where(np.isfinite(expected), expected, -1))
    assert all(0 <= x <= 320 and 0 <= y <= 320 for g in payload["zones"] for r in g["rings"] for x, y in r)


def test_hosted_cpu_prediction_preserves_frozen_sample(hosted, tmp_path):
    item = "2023-06-06_0736"
    result = run_project(
        ROOT / "samples/weedsgalore" / item / "rgb.tif",
        ROOT / "samples/model/unet_rgb.pt",
        tmp_path / "prediction",
    )
    actual = np.load(tmp_path / "prediction" / result["probability"])
    expected = np.load(ROOT / "samples/predictions" / item / "weed_probability.npy")
    assert result["device"] == "cpu"
    assert np.allclose(actual, expected, atol=1e-5, rtol=0)
    assert np.array_equal(actual >= 0.5, expected >= 0.5)


def test_hosted_entry_never_exposes_private_view(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("PESTPREDICT_HOSTED", "1")
    monkeypatch.setenv("PESTPREDICT_PRIVATE_REVIEW", "1")
    app = AppTest.from_file(str(ROOT / "app/hosted_app.py")).run(timeout=30)
    assert not app.exception
    assert "Dhyan Field Demo" not in app.sidebar.radio[0].options
    assert any("Free shared demo" in info.value for info in app.info)
    app.sidebar.radio[0].set_value("Field Analysis").run(timeout=30)
    assert not app.exception
    assert any(b.label == "Clear my session files" for b in app.sidebar.button)


def test_blueprint_only_requests_free_public_safe_service():
    spec = yaml.safe_load((ROOT / "render.yaml").read_text())
    assert set(spec) == {"services"} and len(spec["services"]) == 1
    service = spec["services"][0]
    assert service["plan"] == "free" and service["runtime"] == "python"
    assert "app/hosted_app.py" in service["startCommand"]
    assert "0.0.0.0" in service["startCommand"] and "$PORT" in service["startCommand"]
    env = {entry["key"]: str(entry["value"]) for entry in service["envVars"]}
    assert env["PESTPREDICT_HOSTED"] == "1" and env["PESTPREDICT_PRIVATE_REVIEW"] == "0"
    meta = json.loads((ROOT / "results/test/metrics.json").read_text())
    assert meta["threshold"] == 0.5  # Hosting does not replace the published benchmark.


def test_public_entry_disables_internal_controls_and_telemetry(monkeypatch):
    from streamlit.testing.v1 import AppTest
    from pestpredict.financial_admin import internal_enabled

    monkeypatch.setenv("PESTPREDICT_HOSTED", "0")
    monkeypatch.setenv("PESTPREDICT_INTERNAL_FINANCE", "1")
    monkeypatch.setenv("PESTPREDICT_PRIVATE_REVIEW", "1")
    monkeypatch.setenv("PESTPREDICT_TELEMETRY_DIR", "must-not-be-used")
    monkeypatch.setenv("RENDER_GIT_COMMIT", "a" * 40)
    app = AppTest.from_file(str(ROOT / "app/hosted_app.py")).run(timeout=30)
    assert not app.exception and not internal_enabled()
    import os

    assert "PESTPREDICT_TELEMETRY_DIR" not in os.environ
    assert any(c.value == "Public build · " + "a" * 12 for c in app.caption)
    # URL query values cannot choose an arbitrary Python file or private page.
    app.query_params["page"] = "internal_finance"
    app.query_params["script"] = "app/internal_finance.py"
    app.run()
    assert not app.exception
    assert app.sidebar.radio[0].value == "Dashboard"
    assert not app.get("download_button")
    assert not (ROOT / "app/pages").exists()


def test_deployment_static_serving_is_explicitly_disabled():
    import tomllib

    config = tomllib.loads((ROOT / ".streamlit/config.toml").read_text())
    assert config["server"]["enableStaticServing"] is False
    service = yaml.safe_load((ROOT / "render.yaml").read_text())["services"][0]
    assert service["branch"] == "feature/competition-ready-mvp"
    assert service["autoDeployTrigger"] == "off"
    assert "--server.enableStaticServing false" in service["startCommand"]
    assert "--server.fileWatcherType none" in service["startCommand"]
    env = {entry["key"]: str(entry["value"]) for entry in service["envVars"]}
    assert env["PESTPREDICT_INTERNAL_FINANCE"] == "0"


def test_public_revision_never_dumps_environment(monkeypatch):
    from pestpredict.hosting import public_build_revision

    monkeypatch.setenv("PESTPREDICT_HOSTED", "1")
    monkeypatch.setenv("RENDER_GIT_COMMIT", "not-a-public-git-revision")
    assert public_build_revision() is None
    monkeypatch.setenv("RENDER_GIT_COMMIT", "1" * 40)
    assert public_build_revision() == "1" * 12
    monkeypatch.setenv("PESTPREDICT_HOSTED", "0")
    assert public_build_revision() is None
