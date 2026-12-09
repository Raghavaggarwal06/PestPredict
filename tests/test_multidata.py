import json

import numpy as np
from PIL import Image
import pytest
import torch

from pestpredict.inference import predict_array
from pestpredict.models import UNet, load_checkpoint
from pestpredict.multidata import (
    MAPPINGS,
    MultiSourceTiles,
    augment_rgb,
    build_manifest,
    map_labels,
    map_weedmap_colors,
    read_cofly_binary,
    prepare_tiles,
    read_record,
    validate_manifest,
)
from pestpredict.multitraining import (
    predict_classes,
    semantic_summary,
    train_experiment,
    evaluate_experiment,
    evaluate_binary_holdout,
)


def row(source="weedsgalore", scene="a", group="g", split="train"):
    return {"source": source, "id": scene, "group": group, "split": split, "bands": ["R", "G", "B"]}


def test_unrecognized_labels_never_become_background():
    a = np.array([[0, 1, 2, 10000, 255]], np.uint16)
    assert map_labels(a, MAPPINGS["weedmap"]).tolist() == [[0, 1, 2, 1, 255]]
    with pytest.raises(ValueError, match="Unverified"):
        map_labels(np.array([[7]], np.uint8), MAPPINGS["weedmap"])
    with pytest.raises(ValueError):
        map_labels(np.zeros((2, 2, 3), np.uint8), MAPPINGS["weedmap"])
    colors = np.array([[[0, 0, 0], [0, 255, 0], [255, 0, 0]]], np.uint8)
    assert map_weedmap_colors(colors).tolist() == [[0, 1, 2]]
    colors[0, 1] = [0, 128, 0]
    with pytest.raises(ValueError, match="annotation color"):
        map_weedmap_colors(colors)


def test_group_and_content_leakage_rejected():
    with pytest.raises(ValueError, match="group crosses"):
        validate_manifest({"scenes": [row(), row(scene="b", split="test")]})
    with pytest.raises(ValueError, match="Duplicate source"):
        validate_manifest({"scenes": [row(), row()]})
    with pytest.raises(ValueError, match="content crosses"):
        validate_manifest(
            {
                "scenes": [
                    dict(row(), content_sha256="x"),
                    dict(row(scene="b", group="other", split="test"), content_sha256="x"),
                ]
            }
        )
    with pytest.raises(ValueError, match="genuine RGB"):
        validate_manifest({"scenes": [dict(row(), bands=["R", "G", "NIR"])]})
    with pytest.raises(ValueError, match="Unsupported"):
        validate_manifest({"scenes": [row(source="cofly")]})


def test_weedmap_validity_and_order(tmp_path):
    entry = dict(row(source="weedmap"), images=[], labels="labels.png", validity="valid.png")
    for band, value in zip("RGB", [0, 32768, 65535]):
        p = tmp_path / f"{band}.png"
        Image.fromarray(np.full((2, 3), value, np.uint16)).save(p)
        entry["images"].append(p.name)
    Image.fromarray(np.array([[0, 1, 10000], [2, 0, 1]], np.uint16)).save(tmp_path / "labels.png")
    Image.fromarray(np.array([[255, 255, 255], [0, 255, 255]], np.uint8)).save(tmp_path / "valid.png")
    x, y = read_record(entry, {"weedmap": tmp_path})
    assert x[:, 0, 0].tolist() == pytest.approx([0, 32768 / 65535, 1])
    assert y[0, 0] == 0  # A zero RGB channel is not nodata.
    assert y[0, 2] == 1 and y[1, 0] == 255
    assert (x[:, 1, 0] == 0).all()
    # The actual ETH archive's mask polarity is explicitly recorded as zero-valid.
    entry["mask_valid_value"] = 0
    x, y = read_record(entry, {"weedmap": tmp_path})
    assert y[1, 0] == 2 and y[0, 0] == 255


def test_overlapping_weedmap_map_ids_cannot_be_split():
    with pytest.raises(ValueError, match="maps overlap"):
        validate_manifest({"scenes": [row(source="weedmap", group="rededge-map-003", split="test")]})
    validate_manifest({"scenes": [row(source="weedmap", group="rheinbach-rededge-overlap-component")]})


def test_cofly_nonweed_is_not_a_three_class_training_annotation(tmp_path):
    Image.fromarray(np.full((2, 3, 3), 70, np.uint8)).save(tmp_path / "image.png")
    Image.fromarray(np.array([[0, 1, 2], [3, 0, 0]], np.uint8)).save(tmp_path / "mask.png")
    entry = dict(row(source="cofly"), image="image.png", labels="mask.png")
    x, weeds = read_cofly_binary(entry, tmp_path)
    assert x.shape == (3, 2, 3) and weeds.tolist() == [[False, True, True], [True, False, False]]
    with pytest.raises(ValueError, match="Unsupported source"):
        validate_manifest({"scenes": [entry]})


def test_augmentation_preserves_class_ids_and_invalid_coverage():
    x = np.ones((3, 16, 16), np.float32) * 0.4
    y = np.tile(np.array([0, 1, 2, 255], np.uint8), (16, 4))
    a, b = augment_rgb(x, y, __import__("random").Random(12))
    assert set(np.unique(b)) == {0, 1, 2, 255}
    assert a.dtype == np.float32 and a.flags.c_contiguous and b.flags.c_contiguous
    assert (a[:, b == 255] == 0).all()
    assert 0 <= a.min() <= a.max() <= 1


def test_class_blending_matches_frozen_weed_protocol():
    torch.set_num_threads(2)
    torch.manual_seed(12)
    model = UNet(3, 3, 4)
    x = np.random.default_rng(12).random((3, 35, 39), dtype=np.float32)
    valid = np.ones((35, 39), bool)
    valid[:2] = False
    all_probs = predict_classes(model, x, valid, "cpu", 16, 4)
    weed = predict_array(model, x, valid, "cpu", 16, 4)
    assert np.allclose(all_probs[2], weed, atol=1e-7, equal_nan=True)
    assert np.allclose(all_probs[:, valid].sum(0), 1, atol=1e-6)
    assert np.isnan(all_probs[:, ~valid]).all()
    s = semantic_summary(np.diag([3, 2, 1]))
    assert s["mean_iou"] == 1 and s["per_class_iou"]["crop"] == 1


def fixture_dataset(tmp_path):
    root = tmp_path / "raw"
    (root / "splits").mkdir(parents=True)
    date = root / "2023-05-25"
    (date / "images").mkdir(parents=True)
    (date / "semantics").mkdir()
    for n, split in enumerate(["train", "val", "test"]):
        scene = f"2023-05-25_{n}"
        (root / "splits" / f"{split}.txt").write_text(scene + "\n")
        for b in "RGB":
            Image.fromarray(np.full((24, 24), 70 + n, np.uint8)).save(date / "images" / f"{scene}_{b}.png")
        truth = np.zeros((24, 24), np.uint8)
        truth[5:10] = 1
        truth[12:20] = 2
        Image.fromarray(truth).save(date / "semantics" / f"{scene}.png")
    return root


def test_real_training_checkpoint_and_heldout_evaluation_roundtrip(tmp_path):
    raw = fixture_dataset(tmp_path)
    manifest = build_manifest(raw)
    prepared = tmp_path / "prepared"
    roots = {"weedsgalore": raw}
    prepare_tiles(manifest, roots, prepared, size=16)
    dataset = MultiSourceTiles(prepared, ["weedsgalore"], augment=False)
    assert len(dataset) == 4 and sum(dataset.sampling_weights()) == pytest.approx(1)
    assert sum(dataset.sampling_weights(source_weights={"weedsgalore": 3})) == pytest.approx(3)
    with pytest.raises(ValueError, match="finite and positive"):
        dataset.sampling_weights(source_weights={"weedsgalore": 0})
    cfg = dict(
        seed=42,
        device="cpu",
        num_threads=2,
        sources=["weedsgalore"],
        threshold=0.5,
        bands=["R", "G", "B"],
        patch_size=16,
        overlap=4,
        batch_size=2,
        samples_per_epoch=4,
        base_channels=4,
        in_channels=3,
        num_classes=3,
        epochs=1,
        patience=1,
        learning_rate=0.001,
        min_lr=0.00001,
        weight_decay=0.0001,
        gradient_clip=1,
        dice_weight=0.5,
        weed_tile_boost=1.5,
        inference_batch=2,
    )
    output = tmp_path / "train"
    report = train_experiment(prepared, roots, output, cfg)
    assert report["epochs_run"] == 1 and report["provenance"]["test_used_for_selection"] is False
    _, checkpoint = load_checkpoint(output / "best.pt")
    assert checkpoint["epoch"] == 1 and checkpoint["config"]["threshold"] == 0.5
    metrics = evaluate_experiment(prepared, roots, output / "best.pt", tmp_path / "eval")
    assert metrics["by_source"]["weedsgalore"]["binary"]["valid_pixels"] == 24 * 24
    assert metrics["scenes"][0]["id"] == "2023-05-25_2"
    external = tmp_path / "external"
    external.mkdir()
    Image.fromarray(np.full((24, 24, 3), 70, np.uint8)).save(external / "rgb.png")
    binary_truth = np.zeros((24, 24), np.uint8)
    binary_truth[5:15] = 3
    Image.fromarray(binary_truth).save(external / "labels.png")
    heldout = dict(row(source="cofly", split="test"), image="rgb.png", labels="labels.png")
    binary = evaluate_binary_holdout([heldout], external, output / "best.pt", tmp_path / "binary-eval")
    assert binary["binary"]["valid_pixels"] == 576
    assert binary["crop_iou"] is None and binary["mean_three_class_iou"] is None
    warm = train_experiment(
        prepared, roots, tmp_path / "warm", dict(cfg, initial_checkpoint=str(output / "best.pt"))
    )
    assert warm["provenance"]["initialization"]["sha256"] == report["checkpoint_sha256"]
    assert warm["provenance"]["initialization"]["optimizer_restarted"] is True
    with pytest.raises(FileExistsError):
        train_experiment(prepared, roots, output, cfg)
    forged = json.loads((prepared / "manifest.json").read_text())
    forged["weedsgalore_split_sha256"]["test"] = "changed"
    (prepared / "manifest.json").write_text(json.dumps(forged))
    with pytest.raises(ValueError, match="fingerprint"):
        evaluate_experiment(prepared, roots, output / "best.pt", tmp_path / "bad-eval")
