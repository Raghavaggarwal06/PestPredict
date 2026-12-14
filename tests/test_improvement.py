"""Scientific safeguards for the existing-label follow-up, using synthetic data."""

import copy
import json
from pathlib import Path
import numpy as np
import pytest
import torch
from pestpredict.improvement_data import SceneCrops, validate_manifest, WE3DS_MAPPING
from pestpredict.improvement_training import partial_loss, restore_probabilities


def test_partial_nonweed_does_not_invent_crop_or_soil():
    a = torch.tensor([[[[3.0]], [[1.0]], [[0.0]]]], requires_grad=True)
    b = a.detach()[:, [1, 0, 2]].clone().requires_grad_()
    target = torch.full((1, 1, 1), 3, dtype=torch.long)
    assert torch.allclose(partial_loss(a, target), partial_loss(b, target))
    partial_loss(a, target).backward()
    assert torch.isfinite(a.grad).all()
    assert a.grad[0, 2, 0, 0] > 0  # suppress weed; do not choose one nonweed semantic class


def test_ignore_has_no_gradient_and_all_ignore_is_finite():
    logits = torch.randn(1, 3, 2, 2, requires_grad=True)
    target = torch.full((1, 2, 2), 255, dtype=torch.long)
    loss = partial_loss(logits, target)
    loss.backward()
    assert loss.item() == 0 and logits.grad.abs().sum() == 0


def test_annotation_void_preserves_rgb_but_padding_is_zero(monkeypatch):
    monkeypatch.setattr(
        "pestpredict.improvement_data.read_source",
        lambda r: (np.full((3, 4, 4), 0.6, np.float32), np.full((4, 4), 255, np.uint8)),
    )
    ds = SceneCrops([dict(source="synthetic", split="train")], size=8)
    x, y = ds[0]
    assert (y == 255).all()
    assert (x[0] > 0).sum() == 16
    assert (x[:, x[0] == 0] == 0).all()


def row(ident, split, unit="unit", year=2020):
    return dict(source="we3ds", id=ident, split=split, spatial_unit=unit, year=year, content_sha256=ident)


def test_complete_2021_site_can_only_be_test():
    with pytest.raises(ValueError, match="Freshsite"):
        validate_manifest([row("a", "train", year=2021)])
    assert validate_manifest([row("a", "test", year=2021)])


def test_spatial_and_exact_duplicate_leakage_rejected():
    with pytest.raises(ValueError, match="Spatialunit"):
        validate_manifest([row("a", "train"), row("b", "val")])
    a = row("a", "train", "one")
    b = row("b", "val", "two")
    b["content_sha256"] = "a"
    with pytest.raises(ValueError, match="Duplicateimage"):
        validate_manifest([a, b])


def test_cofly_cannot_supply_semantic_negatives():
    a = row("a", "train")
    a.update(source="cofly", task="semantic")
    with pytest.raises(ValueError, match="CoFly"):
        validate_manifest([a])


def test_probability_restoration_keeps_original_grid_and_mass():
    pytest.importorskip("cv2")
    p = np.full((3, 3, 4), 1 / 3, np.float32)
    p[:, 1, 1] = [0.1, 0.2, 0.7]
    out = restore_probabilities(p, (7, 11))
    assert out.shape == (3, 7, 11)
    np.testing.assert_allclose(out.sum(0), 1, atol=1e-6)
    np.testing.assert_allclose(out[:, 0, 0], 1 / 3, atol=1e-6)


def test_we3ds_crop_ids_and_void_are_explicit():
    assert {k for k, v in WE3DS_MAPPING.items() if v == 1} == {2, 5, 6, 11, 14, 15, 18}
    assert WE3DS_MAPPING[0] == 255 and WE3DS_MAPPING[1] == 0
    assert sum(v == 2 for v in WE3DS_MAPPING.values()) == 10


def test_public_plans_do_not_publish_coordinate_paths():
    for source in ["cofly", "we3ds"]:
        text = Path(
            f"research/improvement/{source}_spatial_plan.json"
            if source == "cofly"
            else "research/improvement/we3ds_split_plan.json"
        ).read_text()
        assert "Lat=" not in text and "Lon=" not in text
        plan = json.loads(text)
        for r in plan["rows"]:
            assert "image" not in r and "lat" not in r and "lon" not in r
    assert copy.deepcopy(WE3DS_MAPPING) == WE3DS_MAPPING


def test_binary_source_crop_presence_is_unknown(monkeypatch):
    from pestpredict.improvement_training import evaluate

    x = np.ones((3, 2, 2), np.float32)
    y = np.array([[3, 3], [2, 3]], np.uint8)
    monkeypatch.setattr(
        "pestpredict.improvement_training.predict_policy",
        lambda *args, **kwargs: np.full((3, 2, 2), 1 / 3, np.float32),
    )
    result = evaluate(
        None, [dict(source="cofly", id="synthetic", task="binary_weed_nonweed")], "cpu", cache=[(x, y)]
    )
    assert result["scenes"][0]["crop_present"] is None
    assert result["by_source"]["cofly"]["semantic"] is None


def test_native_path_does_not_require_optional_opencv(monkeypatch):
    import sys
    from pestpredict.improvement_data import resize_pair

    monkeypatch.setitem(sys.modules, "cv2", None)
    x = np.ones((3, 2, 4), np.float32)
    y = np.zeros((2, 4), np.uint8)
    xx, yy = resize_pair(x, y, 1.0)
    np.testing.assert_array_equal(xx, x)
    np.testing.assert_array_equal(yy, y)
    p = restore_probabilities(x, (2, 4))
    np.testing.assert_allclose(p.sum(0), 1, atol=1e-6)


def test_cofly_reader_keeps_uncertainty_between_crop_and_soil(tmp_path, monkeypatch):
    from PIL import Image
    from pestpredict.improvement_data import read_source
    from pestpredict.multidata import fingerprint

    monkeypatch.chdir(tmp_path)
    root = tmp_path / "data/raw/cofly/CoFly-WeedDB"
    (root / "images").mkdir(parents=True)
    (root / "labels_1d").mkdir()
    image = root / "images/ID_00001_example.png"
    target = root / "labels_1d/ID_00001_example.png"
    rgb = np.array([[[0, 100, 50], [80, 0, 25], [90, 70, 0], [10, 20, 30]]], np.uint8)
    Image.fromarray(rgb).save(image)
    Image.fromarray(np.array([[0, 1, 2, 3]], np.uint8)).save(target)
    x, y = read_source(
        dict(
            source="cofly",
            id="ID_00001",
            content_sha256=fingerprint(image),
            labels_sha256=fingerprint(target),
        )
    )
    np.testing.assert_array_equal(y, [[3, 2, 2, 2]])
    assert x[0, 0, 0] == 0 and x[1, 0, 0] > 0
