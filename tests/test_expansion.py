from pathlib import Path
import numpy as np
from PIL import Image
import pytest
import torch
from pestpredict.expansion_data import (
    CARROT_MAPPING,
    PHENO_MAPPING,
    lcas_labels,
    selected_phenobench,
    validate_field_splits,
    read_expansion,
    center_crop,
)
from pestpredict.multidata import map_labels
from pestpredict.expansion_models import PretrainedUNet, load_research_checkpoint
from pestpredict.expansion_training import complete_metrics


def test_source_mask_ids_are_not_interchangeable():
    raw = np.array([[0, 1, 2]], np.uint8)
    np.testing.assert_array_equal(map_labels(raw, CARROT_MAPPING), [[0, 2, 1]])
    np.testing.assert_array_equal(
        map_labels(np.array([[0, 1, 2, 3, 4]], np.uint16), PHENO_MAPPING), [[0, 1, 2, 255, 255]]
    )
    with pytest.raises(ValueError, match="Unverified"):
        map_labels(np.array([[7]], np.uint16), PHENO_MAPPING)


def test_lcas_expert_palette_and_dual_class_ignore():
    a = np.array([[[0, 0, 0], [255, 0, 0], [0, 0, 255], [255, 0, 255]]], np.uint8)
    np.testing.assert_array_equal(lcas_labels(a), [[0, 1, 2, 255]])
    with pytest.raises(ValueError, match="Unknown"):
        lcas_labels(np.array([[[0, 255, 0]]], np.uint8))


def test_genuine_rgb_and_label_alignment(tmp_path):
    image = tmp_path / "rgb.png"
    labels = tmp_path / "truth.png"
    a = np.zeros((4, 5, 3), np.uint8)
    a[1, 2] = [0, 128, 255]
    Image.fromarray(a).save(image)
    Image.fromarray(np.ones((4, 5), np.uint8)).save(labels)
    row = dict(source="carrotweed", image=str(image), labels=str(labels))
    x, y = read_expansion(row)
    np.testing.assert_allclose(x[:, 1, 2], [0, 128 / 255, 1])
    assert y[1, 2] == 2
    Image.fromarray(np.zeros((5, 4), np.uint8)).save(labels)
    with pytest.raises(ValueError, match="alignment"):
        read_expansion(row)


def test_split_guard_groups_sites_across_dataset_names():
    rows = [
        dict(source="a", id="x", split="train", field_group="same-site"),
        dict(source="b", id="y", split="test", field_group="same-site"),
    ]
    with pytest.raises(ValueError, match="Physical"):
        validate_field_splits(rows)
    rows[1]["field_group"] = "other-site"
    for r in rows:
        r["canonical_rgb_sha256"] = "same"
    with pytest.raises(ValueError, match="Duplicate"):
        validate_field_splits(rows)


def test_pheno_selection_balanced_reproducible_and_prediction_independent():
    paths = [
        Path(f"train/images/{date}_{i:04}.png") for date in ["05-15", "05-26", "06-05"] for i in range(12)
    ]
    a = selected_phenobench(paths, 5)
    b = selected_phenobench(paths[::-1], 5)
    assert a == b and len(a) == 15 and len(set(a)) == 15
    assert {d: sum(p.name.startswith(d) for p in a) for d in ["05-15", "05-26", "06-05"]} == {
        "05-15": 5,
        "05-26": 5,
        "06-05": 5,
    }
    with pytest.raises(ValueError, match="dates"):
        selected_phenobench(paths[:12], 5)


def test_center_crop_keeps_input_truth_geometry():
    y = np.arange(20 * 30).reshape(20, 30)
    x = np.stack([y] * 3)
    xx, yy = center_crop(x, y, 10)
    np.testing.assert_array_equal(yy, y[5:15, 10:20])
    np.testing.assert_array_equal(xx[0], yy)


def test_operating_point_and_crop_harm_metrics():
    result = complete_metrics(np.array([[8, 2], [1, 4]]), np.diag([8, 3, 4]), 2, 10)
    assert result["false_positive_rate"] == 0.2
    assert result["false_negative_rate"] == 0.2
    assert result["crop_to_weed_false_positive_rate"] == 0.2
    assert result["f1"] == pytest.approx(8 / 11)


def test_research_architecture_odd_shape_and_checkpoint(tmp_path):
    torch.set_num_threads(2)
    model = PretrainedUNet().eval()
    x = torch.rand(1, 3, 65, 71)
    with torch.no_grad():
        expected = model(x)
    assert expected.shape == (1, 3, 65, 71)
    assert torch.isfinite(expected).all()
    path = tmp_path / "research.pt"
    torch.save(dict(model=model.state_dict(), config={"architecture": "resnet18_unet"}, epoch=1), path)
    restored, _ = load_research_checkpoint(path)
    with torch.no_grad():
        torch.testing.assert_close(restored(x), expected)
    model.train()
    assert not model.encoder.bn1.training and model.head.training


@pytest.mark.parametrize("key", ["training_ids", "all_training_ids"])
def test_checkpoint_holdout_checks_both_provenance_formats(key):
    from pestpredict.expansion_training import validate_checkpoint_holdout

    row = {"source": "x", "id": "test", "field_group": "unseen"}
    with pytest.raises(ValueError, match="heldout images"):
        validate_checkpoint_holdout({"provenance": {key: ["x/test"]}}, [row])
    with pytest.raises(ValueError, match="physical field"):
        validate_checkpoint_holdout({"provenance": {"field_groups": {"train": ["unseen"]}}}, [row])


def test_test_lock_checks_data_protocol_and_checkpoint(tmp_path, monkeypatch):
    import json
    from pestpredict.expansion_training import require_test_lock
    from pestpredict.multidata import fingerprint

    monkeypatch.chdir(tmp_path)
    dest = tmp_path / "research/expansion"
    dest.mkdir(parents=True)
    protocol = dest / "protocol.json"
    protocol.write_text("{}")
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}")
    checkpoint = tmp_path / "weights.pt"
    checkpoint.write_bytes(b"fixture")
    lock = {
        "manifest_sha256": fingerprint(manifest),
        "protocol_sha256": fingerprint(protocol),
        "models": {"a": {"sha256": fingerprint(checkpoint)}},
    }
    with pytest.raises(ValueError, match="Freeze"):
        require_test_lock(checkpoint, manifest)
    (dest / "locked_models.json").write_text(json.dumps(lock))
    require_test_lock(checkpoint, manifest)
    checkpoint.write_bytes(b"different")
    with pytest.raises(ValueError, match="absent"):
        require_test_lock(checkpoint, manifest)
    protocol.write_text("changed")
    with pytest.raises(ValueError, match="protocol"):
        require_test_lock(checkpoint, manifest)


def test_training_contract_rejects_spectral_and_threshold_changes():
    import json
    from pestpredict.expansion_training import validate_training_contract

    cfg = json.loads(Path("configs/expansion/C.json").read_text())
    # Fail-fast checks do not need a downloaded dataset or pretrained weights.
    cfg["bands"] = ["G", "R", "RE"]
    with pytest.raises(ValueError, match="RGB patch"):
        validate_training_contract(cfg, {"patch_size": 256})
    cfg["bands"] = ["R", "G", "B"]
    cfg["threshold"] = 0.72
    with pytest.raises(ValueError, match="inference protocol"):
        validate_training_contract(cfg, {"patch_size": 256})


def test_changed_annotation_hash_is_rejected(tmp_path):
    image = tmp_path / "rgb.png"
    labels = tmp_path / "mask.png"
    Image.fromarray(np.zeros((3, 3, 3), np.uint8)).save(image)
    Image.fromarray(np.zeros((3, 3), np.uint8)).save(labels)
    row = {"source": "carrotweed", "image": str(image), "labels": str(labels), "labels_sha256": "incorrect"}
    with pytest.raises(ValueError, match="changed after"):
        read_expansion(row)


def test_reporting_honors_crop_constrained_lock_over_larger_f1():
    from pestpredict.expansion_training import locked_comparison_choice

    lock = {
        "validation_selected_candidate": "D",
        "eligible_candidates": ["D"],
        "validation": {"C": {"weed_f1": 0.9}, "D": {"weed_f1": 0.6}},
    }
    assert locked_comparison_choice(lock, ["A", "C", "D"]) == "D"
    lock["eligible_candidates"] = []
    with pytest.raises(ValueError, match="eligibility"):
        locked_comparison_choice(lock, ["C", "D"])
    lock["validation_selected_candidate"] = None
    assert locked_comparison_choice(lock, ["C", "D"]) == "C"
