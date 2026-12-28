import json
import zipfile

import numpy as np
from PIL import Image
import pytest

from pestpredict.dhyan_ui import load_saved_demo, saved_path


def saved_fixture(root):
    """Synthetic saved artifacts only; no real imagery or field coordinates."""
    folder = root / "fixture"
    folder.mkdir(parents=True)
    Image.fromarray(np.zeros((512, 512, 3), np.uint8)).save(folder / "image.png")
    (folder / "mask.tif").write_bytes(b"unit fixture; UI only reads download bytes")
    (folder / "zones.geojson").write_text('{"type":"FeatureCollection","features":[]}')
    with zipfile.ZipFile(root / "annotations_blind.zip", "w") as z:
        z.writestr("README.txt", "Unit fixture only")
    regions = [
        dict(
            region_id=f"DHYAN-R{i:02d}",
            original="fixture/image.png",
            probability_preview="fixture/image.png",
            overlay="fixture/image.png",
            crop="fixture/mask.tif",
            probability="fixture/mask.tif",
            mask="fixture/mask.tif",
            zones="fixture/zones.geojson",
            predicted_pixel_share=0.0,
            candidate_area_m2=0.0,
            zone_count=0,
        )
        for i in range(1, 26)
    ]
    meta = dict(
        threshold=0.5,
        region_size=512,
        region_count=25,
        regions=regions,
        checkpoint_sha256="unit-test-only",
        preparation_seconds=1.0,
        prediction_export_verification_seconds=1.0,
    )
    (root / "demo.json").write_text(json.dumps(meta))


def test_saved_view_validates_manifest_and_blocks_path_escape(tmp_path):
    saved_fixture(tmp_path)
    assert load_saved_demo(tmp_path)["threshold"] == 0.5
    with pytest.raises(ValueError, match="escapes"):
        saved_path(tmp_path, "../outside.png")
    data = json.loads((tmp_path / "demo.json").read_text())
    data["threshold"] = 0.6
    (tmp_path / "demo.json").write_text(json.dumps(data))
    with pytest.raises(ValueError, match="threshold"):
        load_saved_demo(tmp_path)


def test_streamlit_region_switch_is_saved_only_and_has_no_inference_control(tmp_path, monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    saved_fixture(tmp_path / "private")

    def forbidden(*a, **kw):
        raise AssertionError("Saved viewer must never run inference or open source orthomosaic")

    monkeypatch.setattr("pestpredict.dhyan_demo.predict_array", forbidden)
    monkeypatch.setattr("pestpredict.dhyan_demo.load_checkpoint", forbidden)
    script = tmp_path / "view.py"
    script.write_text(
        "from pestpredict.dhyan_ui import render_dhyan_demo\n"
        f"render_dhyan_demo({str(tmp_path / 'private')!r})\n"
    )
    app = AppTest.from_file(str(script)).run(timeout=20)
    assert not app.exception
    assert len(app.selectbox[0].options) == 25
    assert not app.slider and not app.file_uploader
    assert len(app.get("download_button")) == 5
    assert any("permissions are unconfirmed" in w.value for w in app.warning)
    app.selectbox[0].set_value("DHYAN-R25").run(timeout=20)
    assert not app.exception
    assert not app.button  # no processing/training/rethreshold buttons
