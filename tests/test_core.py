import numpy as np
from PIL import Image
import pytest
import rasterio
from rasterio.enums import ColorInterp
from rasterio.transform import from_origin
import torch

from pestpredict.datasets import prepare, TileDataset
from pestpredict.inference import predict_array, predict_raster
from pestpredict.metrics import confusion, summarize
from pestpredict.models import UNet, load_checkpoint, select_device
from pestpredict.preprocessing import IGNORE, normalize, pad_tile, RasterInput, starts
from pestpredict.training import segmentation_loss


def raster(path, data, crs="EPSG:32616", transform=None, nodata=None):
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=data.shape[2],
        height=data.shape[1],
        count=data.shape[0],
        dtype=data.dtype,
        crs=crs,
        transform=transform or from_origin(500000, 4400000, 2, 2),
        nodata=nodata,
    ) as d:
        d.write(data)
        if len(data) == 4:
            d.colorinterp = (ColorInterp.red, ColorInterp.green, ColorInterp.blue, ColorInterp.alpha)


def test_normalization_8_and_16_bit():
    assert normalize(np.array([[[0, 255]]], np.uint8)).tolist() == [[[0.0, 1.0]]]
    x = normalize(np.array([[[32768, 65535]]], np.uint16))
    assert x[0, 0, 0] == pytest.approx(32768 / 65535)
    assert x[0, 0, 1] == 1
    with pytest.raises(ValueError, match="Explicit"):
        normalize(np.ones((3, 2, 2), np.float32))
    with pytest.raises(ValueError):
        normalize(np.ones((3, 2, 2), np.uint16), [0, 1, 2])
    assert normalize(np.ones((3, 2, 2), np.float32) * 100, [100, 200, 400])[:, 0, 0].tolist() == [
        1,
        0.5,
        0.25,
    ]


def test_transparency_nodata_black_and_band_order(tmp_path):
    data = np.full((4, 4, 5), 100, np.uint8)
    data[3] = 255
    data[3, 0, 0] = 0
    data[:3, 1, 1] = 0
    data[:3, 2, 2] = 255
    data[2, 3, 3] = 77
    path = tmp_path / "rgba.tif"
    raster(path, data)
    with RasterInput(path, (3, 2, 1), invalid_value=255) as src:
        x, valid = src.read()
        assert src.georeferenced
        assert not valid[0, 0] and valid[1, 1] and not valid[2, 2]
        assert x[0, 3, 3] == pytest.approx(77 / 255)
        assert np.all(x[:, ~valid] == 0)
    with pytest.raises(ValueError, match="alpha"):
        with RasterInput(path, (1, 2, 4)):
            pass
    raster(tmp_path / "nodata.tif", np.array([[[10, 65535], [15, 20]]] * 3, np.uint16), nodata=65535)
    with RasterInput(tmp_path / "nodata.tif") as src:
        _, valid = src.read()
        assert not valid[0, 1]


def test_float_nan_mask(tmp_path):
    a = np.ones((3, 2, 2), np.float32)
    a[:, 0, 0] = np.nan
    raster(tmp_path / "float.tif", a)
    with RasterInput(tmp_path / "float.tif", scale=1) as src:
        image, valid = src.read()
        assert not valid[0, 0]
        assert np.isfinite(image).all()


def test_padding_and_coverage():
    x, y = pad_tile(np.ones((3, 9, 11)), np.ones((9, 11), np.uint8), 16)
    assert x.shape == (3, 16, 16) and y.shape == (16, 16)
    assert np.all(y[9:] == IGNORE) and np.all(y[:, 11:] == IGNORE)
    for length in [1, 15, 16, 17, 77]:
        covered = np.zeros(length)
        for start in starts(length, 16, 7):
            covered[start : start + 16] += 1
        assert (covered > 0).all()
    with pytest.raises(ValueError):
        starts(55, 16, 16)


def test_metrics_ignore_and_undefined():
    truth = np.array([0, 0, 1, 1, 1])
    pred = np.array([0, 1, 0, 1, 0])
    m = confusion(truth, pred, np.array([1, 1, 1, 1, 0], bool))
    assert m.tolist() == [[1, 1], [1, 1]]
    metrics = summarize(m)
    assert metrics["precision"] == 0.5 and metrics["recall"] == 0.5 and metrics["f1"] == 0.5
    assert metrics["iou"] == pytest.approx(1 / 3)
    assert metrics["weed_prevalence"] == 0.5 and metrics["predicted_coverage"] == 0.5
    assert summarize(np.zeros((2, 2), int))["iou"] is None


@pytest.mark.parametrize("channels", [3, 5])
def test_model_loss_and_checkpoint(channels, tmp_path):
    torch.set_num_threads(2)
    model = UNet(channels, 3, 4)
    x = torch.rand(1, channels, 31, 33)
    logits = model(x)
    assert logits.shape == (1, 3, 31, 33)
    y = torch.zeros((1, 31, 33), dtype=torch.long)
    y[:, 0] = IGNORE
    loss = segmentation_loss(logits, y)
    assert torch.isfinite(loss)
    loss.backward()
    assert model.head.weight.grad.abs().sum() > 0
    cfg = dict(in_channels=channels, num_classes=3, base_channels=4)
    torch.save({"model": model.state_dict(), "config": cfg}, tmp_path / "model.pt")
    loaded, _ = load_checkpoint(tmp_path / "model.pt")
    assert torch.allclose(model(x), loaded(x))
    assert select_device("cpu").type == "cpu"


class ConstantModel(torch.nn.Module):
    def forward(self, x):
        result = torch.zeros((len(x), 3, *x.shape[2:]), device=x.device)
        result[:, 2] = 2
        return result


def test_overlap_blending_no_borders_or_nodata_predictions():
    x = np.ones((3, 43, 53), np.float32)
    valid = np.ones((43, 53), bool)
    valid[:3] = False
    p = predict_array(ConstantModel(), x, valid, "cpu", 16, 7)
    expected = np.exp(2) / (np.exp(2) + 2)
    assert np.allclose(p[valid], expected)
    assert np.isnan(p[~valid]).all()


def test_author_splits_preserved_before_tiling(tmp_path):
    raw = tmp_path / "raw"
    (raw / "splits").mkdir(parents=True)
    scenes = ["2023-05-25_a", "2023-05-30_b", "2023-06-06_c"]
    for split, scene in zip(["train", "val", "test"], scenes):
        (raw / "splits" / f"{split}.txt").write_text(scene + "\n")
        date = raw / scene[:10]
        (date / "images").mkdir(parents=True)
        (date / "semantics").mkdir()
        for b in ["R", "G", "B", "NIR", "RE"]:
            Image.fromarray(np.full((18, 19), 32768, np.uint16)).save(date / "images" / f"{scene}_{b}.png")
        y = np.zeros((18, 19), np.uint8)
        y[3:5] = 1
        y[8:12] = 5
        Image.fromarray(y).save(date / "semantics" / f"{scene}.png")
    m = prepare(raw, tmp_path / "prepared", 16, ("R", "G", "B", "NIR", "RE"))
    assert len(m["tiles"]) == 12
    for split, scene in zip(["train", "val", "test"], scenes):
        assert {r["scene"] for r in m["tiles"] if r["split"] == split} == {scene}
    ds = TileDataset(tmp_path / "prepared", "train", True)
    x, y = ds[0]
    assert x.shape == (5, 16, 16)
    assert set(y.numpy().ravel()) <= {0, 1, 2, IGNORE}
    (raw / "splits" / "test.txt").write_text(scenes[0] + "\n")
    with pytest.raises(ValueError, match="overlapping"):
        prepare(raw, tmp_path / "bad", 16)


def test_full_raster_and_pixel_only_outputs(tmp_path):
    model = UNet(3, 3, 4)
    cfg = dict(
        in_channels=3,
        num_classes=3,
        base_channels=4,
        patch_size=16,
        overlap=4,
        threshold=0.5,
        bands=["R", "G", "B"],
    )
    torch.save({"model": model.state_dict(), "config": cfg}, tmp_path / "m.pt")
    a = np.full((3, 23, 27), 100, np.uint8)
    a[:, 0] = 0
    path = tmp_path / "geo.tif"
    raster(path, a)
    meta = predict_raster(path, tmp_path / "m.pt", tmp_path / "geo", device="cpu")
    assert meta["georeferenced"] and meta["valid_pixels"] == 22 * 27
    with rasterio.open(tmp_path / "geo" / "weed_mask.tif") as src, rasterio.open(path) as orig:
        assert src.transform == orig.transform and src.crs == orig.crs
        assert np.all(src.read(1)[0] == 255)
    Image.fromarray(np.moveaxis(a, 0, -1)).save(tmp_path / "pixel.png")
    meta = predict_raster(tmp_path / "pixel.png", tmp_path / "m.pt", tmp_path / "pixel", device="cpu")
    assert not meta["georeferenced"]
    assert (tmp_path / "pixel" / "weed_mask.png").exists()
    assert (tmp_path / "pixel" / "weed_probability.npy").exists()
    assert not list((tmp_path / "pixel").glob("*.geojson"))
    assert not list((tmp_path / "pixel").glob("*.tif"))
