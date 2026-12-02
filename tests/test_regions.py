import json
import zipfile

import numpy as np
from PIL import Image
import pytest
import rasterio
from rasterio.enums import ColorInterp
from rasterio.transform import Affine, from_origin
from rasterio.windows import Window
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import unary_union
import torch

from pestpredict.preprocessing import RasterInput
from pestpredict.regions import sample_regions, crop_region
from pestpredict.geospatial import generate_zones, polygonize, project
from pestpredict.dhyan_demo import export_blind_annotations, run_predictions, source_identity, file_hash
from pestpredict.models import UNet


def rgba(path, height=160, width=160, transform=None, nodata=0):
    yy, xx = np.indices((height, width))
    image = np.stack([20 + xx % 170, 30 + yy % 170, (xx + yy) % 170, np.full((height, width), 255)]).astype(
        "uint8"
    )
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=width,
        height=height,
        count=4,
        dtype="uint8",
        crs=32616,
        transform=transform or from_origin(500000, 4400000, 0.005, 0.005),
        nodata=nodata,
    ) as dst:
        dst.write(image)
        dst.colorinterp = (ColorInterp.red, ColorInterp.green, ColorInterp.blue, ColorInterp.alpha)
    return image


def test_alpha_overrides_colliding_zero_nodata_but_not_transparency(tmp_path):
    path = tmp_path / "rgba.tif"
    image = rgba(path, 16, 16)
    image[:3, 0, :4] = np.array([[0, 9, 9, 0], [9, 0, 9, 0], [9, 9, 0, 0]])
    image[3, 1, 1] = 0
    with rasterio.open(path, "r+") as dst:
        dst.write(image)
    with RasterInput(path) as src:
        x, valid = src.read()
        assert valid[0, :4].all()  # R=0, G=0, B=0 and opaque black are valid.
        assert not valid[1, 1]
        assert np.array_equal(x[:, 0, :4], image[:3, 0, :4].astype("float32") / 255)
        assert valid.sum() == 255


def test_explicit_dataset_mask_still_overrides_opaque_alpha(tmp_path):
    path = tmp_path / "rgba.tif"
    rgba(path, 16, 16)
    mask = np.full((16, 16), 255, np.uint8)
    mask[4, 5] = 0
    with rasterio.Env(GDAL_TIFF_INTERNAL_MASK=True), rasterio.open(path, "r+") as dst:
        dst.write_mask(mask)
    with RasterInput(path) as src:
        _, valid = src.read()
        assert not valid[4, 5] and valid[0, 0]


def test_alpha_does_not_validate_nonfinite_values(tmp_path):
    path = tmp_path / "float.tif"
    image = np.ones((4, 16, 16), np.float32)
    image[0, 3, 3] = np.nan
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=16,
        height=16,
        count=4,
        dtype="float32",
        transform=from_origin(100, 100, 1, 1),
    ) as dst:
        dst.write(image)
        dst.colorinterp = (ColorInterp.red, ColorInterp.green, ColorInterp.blue, ColorInterp.alpha)
    with RasterInput(path, scale=1) as src:
        _, valid = src.read()
        assert not valid[3, 3]


def test_seeded_sampling_is_bounded_nonoverlapping_and_prediction_independent(tmp_path, monkeypatch):
    path = tmp_path / "rgba.tif"
    rgba(path)

    def forbidden(*a, **kw):
        raise AssertionError("Sampling must not call the model")

    monkeypatch.setattr("pestpredict.dhyan_demo.predict_array", forbidden)
    original_read = RasterInput.read

    def bounded(self, window=None):
        assert window is not None and window.width <= 16 and window.height <= 16
        return original_read(self, window)

    monkeypatch.setattr(RasterInput, "read", bounded)
    before = file_hash(path)
    a = sample_regions(path, size=16, candidates_per_cell=3, max_attempts_per_cell=5)
    b = sample_regions(path, size=16, candidates_per_cell=3, max_attempts_per_cell=5)
    assert a == b
    assert len(a["regions"]) == 25 and a["candidate_windows_examined"] <= 125
    assert file_hash(path) == before
    for i, r in enumerate(a["regions"]):
        for s in a["regions"][i + 1 :]:
            assert (
                r["row"] + 16 <= s["row"]
                or s["row"] + 16 <= r["row"]
                or r["col"] + 16 <= s["col"]
                or s["col"] + 16 <= r["col"]
            )


def test_crop_preserves_raw_pixels_alpha_crs_and_rotated_window_transform(tmp_path):
    source = tmp_path / "source.tif"
    transform = Affine(0.02, 0.003, 500000, 0.004, -0.02, 4400000)
    raw = rgba(source, transform=transform)
    dest = tmp_path / "crops" / "region.tif"
    crop_region(source, dest, row=21, col=37, size=32)
    with rasterio.open(source) as original, rasterio.open(dest) as cropped:
        assert np.array_equal(cropped.read(), raw[:, 21:53, 37:69])
        assert cropped.crs == original.crs
        assert cropped.transform == original.window_transform(Window(37, 21, 32, 32))
        assert cropped.nodata is None
        for x, y in [(0, 0), (0.5, 0.5), (32, 32)]:
            assert cropped.transform @ (x, y) == pytest.approx(original.transform @ (x + 37, y + 21))
    with RasterInput(source) as original, RasterInput(dest) as cropped:
        assert np.array_equal(original.read(Window(37, 21, 32, 32))[1], cropped.read()[1])
    with pytest.raises(ValueError, match="exceeds"):
        crop_region(source, tmp_path / "out.tif", 150, 150, 32)


def test_cropped_polygon_coordinates_match_source_pixel_locations(tmp_path):
    source, dest = tmp_path / "source.tif", tmp_path / "crop.tif"
    rgba(source)
    crop_region(source, dest, 21, 37, 32)
    mask = np.zeros((32, 32), np.uint8)
    mask[3:8, 2:7] = 1
    with rasterio.open(source) as original, rasterio.open(dest) as cropped:
        native = polygonize(mask, cropped.transform)
        assert native.bounds == pytest.approx(
            (
                500000 + (37 + 2) * 0.005,
                4400000 - (21 + 8) * 0.005,
                500000 + (37 + 7) * 0.005,
                4400000 - (21 + 3) * 0.005,
            )
        )
        zones, summary = generate_zones(mask, np.ones(mask.shape, bool), cropped.transform, cropped.crs)
        to_native = Transformer.from_crs(4326, original.crs, always_xy=True).transform
        restored = unary_union([project(to_native, shape(f["geometry"])) for f in zones["features"]])
        assert restored.bounds == pytest.approx(native.bounds, abs=1e-6)
        assert summary["candidate_area_m2"] == pytest.approx(25 * 0.005**2, rel=0.002)


def test_annotation_kit_is_blank_and_contains_no_model_or_geographic_files(tmp_path):
    source = tmp_path / "source.tif"
    rgba(source, 32, 32)
    with rasterio.open(source, "r+") as dst:
        a = dst.read(4)
        a[0, 0] = 0
        dst.write(a, 4)
    crop_region(source, tmp_path / "run/regions/DHYAN-R01/rgb.tif", 0, 0, 16)
    root = tmp_path / "run"
    export_blind_annotations(root, ["DHYAN-R01"])
    kit = root / "annotations_blind"
    array = np.asarray(Image.open(kit / "DHYAN-R01/annotation.png"))
    assert array[0, 0] == 254 and (array[1:] == 255).all()
    with Image.open(kit / "DHYAN-R01/image.png") as im:
        assert not im.getexif()
    manifest = json.loads((kit / "annotation_manifest.json").read_text())
    assert set(manifest["classes"]) == {"0", "1", "2", "3"}
    with zipfile.ZipFile(root / "annotations_blind.zip") as z:
        assert all(
            not any(t in n for t in ["predict", "probability", "overlay", ".tif", ".geojson"])
            for n in z.namelist()
        )
        assert "DHYAN-R01/annotation.png" in z.namelist()


def test_end_to_end_saved_regions_keep_checkpoint_and_blind_kit_unchanged(tmp_path):
    torch.set_num_threads(2)
    source = tmp_path / "source.tif"
    rgba(source, 32, 32)
    root = tmp_path / "run"
    entry = dict(region_id="DHYAN-R01", row=0, col=0, size=16)
    crop_region(source, root / "regions/DHYAN-R01/rgb.tif", 0, 0, 16)
    with rasterio.open(root / "regions/DHYAN-R01/rgb.tif") as d:
        Image.fromarray(np.moveaxis(d.read([1, 2, 3]), 0, -1)).save(root / "regions/DHYAN-R01/original.png")
    export_blind_annotations(root, ["DHYAN-R01"])
    selection = dict(
        source=str(source),
        source_identity=source_identity(source),
        region_size=16,
        regions=[entry],
        seed=42,
        strategy="unit fixture",
        candidate_windows_examined=1,
        permissions={"public_display": "unconfirmed"},
    )
    (root / "selection.json").write_text(json.dumps(selection))
    (root / "preparation.json").write_text(json.dumps({"selection_crop_annotation_seconds": 0}))
    cfg = dict(
        in_channels=3,
        num_classes=3,
        base_channels=4,
        bands=["R", "G", "B"],
        weed_class=2,
        patch_size=16,
        overlap=4,
    )
    checkpoint = tmp_path / "model.pt"
    torch.save({"model": UNet(3, 3, 4).state_dict(), "config": cfg}, checkpoint)
    before = file_hash(checkpoint)
    result = run_predictions(root, checkpoint, "cpu")
    assert result["verification"]["checkpoint_unchanged"] and result["threshold"] == 0.5
    assert before == file_hash(checkpoint)
    assert result["region_count"] == 1
    assert (root / "predictions/DHYAN-R01/weed_probability.tif").exists()
    assert (root / "predictions/DHYAN-R01/candidate_zones.geojson").exists()
