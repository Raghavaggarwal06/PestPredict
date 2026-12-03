import json
import numpy as np
from PIL import Image
import pytest
import rasterio
from rasterio.transform import from_origin

from pestpredict.demo import rethreshold
from pestpredict.geospatial import export_zones


@pytest.mark.parametrize("geo", [False, True])
def test_threshold_updates_full_mask_and_export_provenance(tmp_path, geo):
    src = tmp_path / "source"
    src.mkdir()
    p = np.array([[0.1, 0.5, 0.9], [np.nan, 0.7, 0.2]], np.float32)
    Image.fromarray(np.full((2, 3, 3), 100, np.uint8)).save(src / "original_preview.png")
    if geo:
        name = "prob.tif"
        with rasterio.open(
            src / name,
            "w",
            driver="GTiff",
            width=3,
            height=2,
            count=1,
            dtype="float32",
            crs=32616,
            transform=from_origin(500000, 4400000, 1, 1),
            nodata=-9999,
        ) as dst:
            dst.write(np.nan_to_num(p, nan=-9999), 1)
    else:
        name = "prob.npy"
        np.save(src / name, p)
    meta = dict(
        probability=name,
        georeferenced=geo,
        source="test fixture",
        model_identifier="unit-test-only",
        threshold=0.5,
    )
    (src / "prediction.json").write_text(json.dumps(meta))
    m = rethreshold(src, 0.6, tmp_path / "adjusted")
    assert m["threshold"] == 0.6 and m["flagged_pixels"] == 2 and m["valid_pixels"] == 5
    if geo:
        with rasterio.open(tmp_path / "adjusted" / m["mask"]) as d:
            assert d.read(1).tolist() == [[0, 0, 1], [255, 1, 0]]
        coll, summary = export_zones(
            tmp_path / "adjusted" / m["mask"], tmp_path / "zones.geojson", prediction_metadata=m
        )
        assert summary["candidate_area_m2"] == pytest.approx(2, rel=0.002)
        assert all(f["properties"]["threshold"] == 0.6 for f in coll["features"])
        # A threshold change without probabilities is refused, rather than mislabeled.
        with pytest.raises(ValueError, match="Cannot change threshold"):
            export_zones(
                tmp_path / "adjusted" / m["mask"],
                tmp_path / "bad.geojson",
                threshold=0.8,
                prediction_metadata=m,
            )
    else:
        mask = np.asarray(Image.open(tmp_path / "adjusted" / m["mask"]))
        assert mask.tolist() == [[0, 0, 1], [255, 1, 0]]
        assert not list((tmp_path / "adjusted").glob("*.geojson"))
