"""Recorded RGB ablations; scene-level validation, frozen threshold, no test selection."""

from __future__ import annotations

import json
from pathlib import Path
import random
import time

import numpy as np
import torch
from torch.utils.data import DataLoader, WeightedRandomSampler

from .inference import blend_weights
from .metrics import confusion, summarize
from .models import UNet, load_checkpoint, select_device
from .multidata import MultiSourceTiles, fingerprint, read_record, validate_manifest, read_cofly_binary
from .preprocessing import IGNORE, starts
from .training import segmentation_loss


@torch.inference_mode()
def predict_classes(model, image, valid, device, size=256, overlap=64, batch_size=1):
    """Blend all three probabilities using the baseline's native-resolution windows."""
    if image.shape != (3, *valid.shape):
        raise ValueError("RGB and validity shapes disagree")
    h, w = valid.shape
    total, count = np.zeros((3, h, w), np.float32), np.zeros((h, w), np.float32)
    weights = blend_weights(size)
    windows = [
        (r, c)
        for r in starts(h, size, overlap)
        for c in starts(w, size, overlap)
        if valid[r : r + size, c : c + size].any()
    ]
    model.eval()
    for index in range(0, len(windows), batch_size):
        positions = windows[index : index + batch_size]
        tiles = np.zeros((len(positions), 3, size, size), np.float32)
        for n, (r, c) in enumerate(positions):
            rh, cw = min(size, h - r), min(size, w - c)
            tiles[n, :, :rh, :cw] = image[:, r : r + rh, c : c + cw]
        probability = model(torch.from_numpy(tiles).to(device)).softmax(1).cpu().numpy()
        for n, (r, c) in enumerate(positions):
            rh, cw = min(size, h - r), min(size, w - c)
            weight = weights[:rh, :cw] * valid[r : r + rh, c : c + cw]
            total[:, r : r + rh, c : c + cw] += probability[n, :, :rh, :cw] * weight
            count[r : r + rh, c : c + cw] += weight
    np.divide(total, count[None], out=total, where=count[None] > 0)
    total[:, count == 0] = np.nan
    return total


def semantic_summary(matrix):
    matrix = np.asarray(matrix)
    denominator = matrix.sum(0) + matrix.sum(1) - matrix.diagonal()
    ious = [float(matrix[i, i] / denominator[i]) if denominator[i] else None for i in range(3)]
    present = [v for v in ious if v is not None]
    return {
        "confusion_matrix": matrix.tolist(),
        "order": ["background", "crop", "weed"],
        "per_class_iou": dict(zip(["background", "crop", "weed"], ious)),
        "mean_iou": float(np.mean(present)) if present else None,
        "rule": "Argmax of three blended softmax channels; separate from binary weed threshold 0.5.",
    }


def score_records(model, records, roots, device, cfg, save=None, inference_batch=1):
    binary, semantic, scene_rows = {}, {}, []
    started = time.monotonic()
    for row in records:
        image, target = read_record(row, roots)
        valid = target != IGNORE
        p = predict_classes(model, image, valid, device, cfg["patch_size"], cfg["overlap"], inference_batch)
        matrix = confusion(target == 2, p[2] >= cfg["threshold"], valid)
        prediction = np.nan_to_num(p, nan=-1).argmax(0)
        multi = np.bincount(3 * target[valid].astype(int) + prediction[valid], minlength=9).reshape(3, 3)
        source = row["source"]
        binary.setdefault(source, np.zeros((2, 2), np.int64))[:] += matrix
        semantic.setdefault(source, np.zeros((3, 3), np.int64))[:] += multi
        scene_rows.append(
            {
                "source": source,
                "id": row["id"],
                "group": row["group"],
                "binary": summarize(matrix),
                "semantic": semantic_summary(multi),
            }
        )
        if save:
            dest = Path(save) / source
            dest.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(dest / f"{row['id']}.npz", probability=p, target=target)
    per_source = {
        source: {
            "binary": summarize(matrix),
            "semantic": semantic_summary(semantic[source]),
            "scenes": sum(r["source"] == source for r in records),
        }
        for source, matrix in binary.items()
    }
    total = {"binary": summarize(sum(binary.values())), "semantic": semantic_summary(sum(semantic.values()))}
    return {
        "by_source": per_source,
        "pooled_pixel_weighted": total,
        "scenes": scene_rows,
        "macro_source_weed_f1": float(np.mean([m["binary"]["f1"] or 0 for m in per_source.values()])),
        "seconds": time.monotonic() - started,
    }


def train_experiment(prepared, roots, output, cfg):
    output = Path(output)
    if output.exists():
        raise FileExistsError("Experiment output already exists; no checkpoint overwrite")
    output.mkdir(parents=True)
    cfg = dict(cfg)
    if cfg["threshold"] != 0.5 or cfg["bands"] != ["R", "G", "B"]:
        raise ValueError("This preregistered experiment requires RGB and frozen threshold 0.5")
    if cfg.get("normalization", "dtype_max") != "dtype_max":
        raise ValueError("This RGB experiment requires verified dtype scaling")
    cfg["normalization"] = "dtype_max"
    seed = cfg["seed"]
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(cfg.get("num_threads", 4))
    device = select_device(cfg["device"])
    dataset = MultiSourceTiles(prepared, cfg["sources"], augmentation=cfg.get("augmentation"))
    manifest = dataset.manifest
    if manifest["patch_size"] != cfg["patch_size"] or cfg["num_classes"] != 3 or cfg["in_channels"] != 3:
        raise ValueError("Prepared dimensions/classes do not match the RGB training configuration")
    validation = [r for r in manifest["scenes"] if r["split"] == "val" and r["source"] in cfg["sources"]]
    if not validation:
        raise ValueError("A held-out validation split is required")
    counts = np.sum([r["class_pixels"] for r in dataset.entries], axis=0)
    weights = 1 / np.sqrt(np.maximum(counts, 1) / counts.sum())
    weights /= weights.mean()
    weight_tensor = torch.tensor(weights, device=device, dtype=torch.float32)
    generator = torch.Generator().manual_seed(seed)
    sampler = WeightedRandomSampler(
        dataset.sampling_weights(cfg["weed_tile_boost"], cfg.get("source_sampling_weights")),
        cfg["samples_per_epoch"],
        replacement=True,
        generator=generator,
    )
    loader = DataLoader(dataset, batch_size=cfg["batch_size"], sampler=sampler, num_workers=0)
    model = UNet(3, 3, cfg["base_channels"]).to(device)
    initialization = None
    if cfg.get("initial_checkpoint"):
        initial, info = load_checkpoint(cfg["initial_checkpoint"], device)
        allowed = {f"{r['source']}/{r['id']}" for r in manifest["scenes"] if r["split"] == "train"}
        inherited = set(info["provenance"].get("all_training_ids", []))
        if not inherited or not inherited <= allowed:
            raise ValueError("Warm-start training provenance is absent or crosses held-out splits")
        if info["provenance"]["split_sha256"] != manifest["weedsgalore_split_sha256"]:
            raise ValueError("Warm-start split fingerprints disagree")
        for key in ("base_channels", "in_channels", "num_classes", "bands", "normalization"):
            if info["config"][key] != cfg[key]:
                raise ValueError("Warm-start architecture or preprocessing mismatch")
        model.load_state_dict(initial.state_dict())
        del initial
        initialization = {
            "sha256": fingerprint(cfg["initial_checkpoint"]),
            "epoch": info["epoch"],
            "training_ids": sorted(inherited),
            "optimizer_restarted": True,
        }
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=cfg["learning_rate"], weight_decay=cfg["weight_decay"]
    )
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, cfg["epochs"], eta_min=cfg["min_lr"])
    provenance = {
        "manifest_sha256": fingerprint(Path(prepared) / "manifest.json"),
        "split_sha256": manifest["weedsgalore_split_sha256"],
        "scenes": {
            split: [
                r["id"] for r in manifest["scenes"] if r["source"] == "weedsgalore" and r["split"] == split
            ]
            for split in ("train", "val", "test")
        },
        "all_training_ids": [
            f"{r['source']}/{r['id']}"
            for r in manifest["scenes"]
            if r["split"] == "train" and r["source"] in cfg["sources"]
        ],
        "all_validation_ids": [f"{r['source']}/{r['id']}" for r in validation],
        "sources": cfg["sources"],
        "split_strategy": manifest["split_policy"],
        "class_pixel_counts": counts.tolist(),
        "class_weights": weights.tolist(),
        "device": str(device),
        "torch_version": str(torch.__version__),
        "selection": "Maximum macro source weed F1 on full validation scenes; threshold fixed at 0.5.",
        "test_used_for_selection": False,
        "initialization": initialization,
    }
    history, best, stale = [], -1.0, 0
    started = time.monotonic()
    for epoch in range(1, cfg["epochs"] + 1):
        epoch_start = time.monotonic()
        model.train()
        losses = []
        for x, y in loader:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad(set_to_none=True)
            loss = segmentation_loss(model(x), y, weight_tensor, cfg["dice_weight"])
            if not torch.isfinite(loss):
                raise RuntimeError("Nonfinite training loss")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), cfg["gradient_clip"])
            optimizer.step()
            losses.append(loss.item())
        training_seconds = time.monotonic() - epoch_start
        score = score_records(model, validation, roots, device, cfg, inference_batch=cfg["inference_batch"])
        record = {
            "epoch": epoch,
            "train_loss": float(np.mean(losses)),
            "validation": score["by_source"],
            "validation_score": score["macro_source_weed_f1"],
            "lr": optimizer.param_groups[0]["lr"],
            "training_seconds": training_seconds,
            "validation_seconds": score["seconds"],
            "seconds": time.monotonic() - epoch_start,
        }
        history.append(record)
        print(json.dumps(record), flush=True)
        (output / "history.json").write_text(json.dumps(history, indent=2))
        if record["validation_score"] > best + cfg.get("min_delta", 0.0001):
            best, stale = record["validation_score"], 0
            # CPU copies leave the live module and optimizer state on the GPU.
            state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
            torch.save(
                {
                    "model": state,
                    "config": cfg,
                    "epoch": epoch,
                    "provenance": provenance,
                    "validation_score": best,
                },
                output / "best.pt",
            )
        else:
            stale += 1
        scheduler.step()
        if stale >= cfg["patience"]:
            break
    report = {
        "config": cfg,
        "provenance": provenance,
        "epochs_run": len(history),
        "best_validation_score": best,
        "seconds": time.monotonic() - started,
        "training_seconds": sum(r["training_seconds"] for r in history),
        "validation_seconds": sum(r["validation_seconds"] for r in history),
        "checkpoint_sha256": fingerprint(output / "best.pt"),
        "parameters": sum(p.numel() for p in model.parameters()),
    }
    (output / "run.json").write_text(json.dumps(report, indent=2))
    return report


def evaluate_experiment(prepared, roots, checkpoint, output, device="cpu"):
    output = Path(output)
    if output.exists():
        raise FileExistsError("Evaluation output exists")
    output.mkdir(parents=True)
    torch.set_num_threads(4)
    model, info = load_checkpoint(checkpoint, device)
    manifest = validate_manifest(json.loads((Path(prepared) / "manifest.json").read_text()))
    if manifest["weedsgalore_split_sha256"] != info["provenance"]["split_sha256"]:
        raise ValueError("Original WeedsGalore split fingerprint mismatch")
    records = [r for r in manifest["scenes"] if r["split"] == "test"]
    trained = set(info["provenance"].get("all_training_ids", []))
    trained |= {"weedsgalore/" + s for s in info["provenance"]["scenes"]["train"]}
    if trained & {r["source"] + "/" + r["id"] for r in records}:
        raise ValueError("Training/test scene leakage")
    report = score_records(
        model,
        records,
        roots,
        torch.device(device),
        info["config"],
        save=output / "predictions",
        inference_batch=1,
    )
    report.update(
        checkpoint_sha256=fingerprint(checkpoint),
        checkpoint_epoch=info["epoch"],
        threshold=0.5,
        split="test",
        device=device,
        protocol="Native-resolution 256px windows / 64px overlap / Hanning blend / "
        "RGB dtype scaling / threshold 0.5 / every valid pixel counted once.",
    )
    (output / "metrics.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    return report


def evaluate_binary_holdout(records, root, checkpoint, output, device="cpu"):
    """A separate task report: no invented crop IoU or crop/background labels."""
    output = Path(output)
    if output.exists():
        raise FileExistsError("Binary evaluation already exists")
    output.mkdir(parents=True)
    if any(r["source"] != "cofly" or r["split"] != "test" for r in records):
        raise ValueError("Only the locked CoFly holdout is supported")
    torch.set_num_threads(4)
    model, info = load_checkpoint(checkpoint, device)
    if "cofly" in info["provenance"].get("sources", []):
        raise ValueError("CoFly was used for training; no independent evaluation")
    cfg = info["config"]
    matrix, rows = np.zeros((2, 2), np.int64), []
    started = time.monotonic()
    for n, row in enumerate(records):
        image, truth = read_cofly_binary(row, root)
        valid = np.ones(truth.shape, bool)
        p = predict_classes(model, image, valid, torch.device(device), cfg["patch_size"], cfg["overlap"])
        m = confusion(truth, p[2] >= 0.5, valid)
        matrix += m
        rows.append({"id": row["id"], **summarize(m)})
        # Three prediction-independent filename-order examples, kept local.
        if n in (0, len(records) // 2, len(records) - 1):
            np.savez_compressed(output / f"{row['id']}.npz", probability=p[2], truth=truth)
        if (n + 1) % 25 == 0:
            print(f"CoFly {n + 1}/{len(records)}", flush=True)
    report = {
        "dataset": "CoFly-WeedDB",
        "images": len(records),
        "independent_physical_fields": 1,
        "split": "Entire labeled source held out from all A/B/C training and validation",
        "checkpoint_sha256": fingerprint(checkpoint),
        "checkpoint_epoch": info["epoch"],
        "threshold": 0.5,
        "device": device,
        "binary": summarize(matrix),
        "crop_iou": None,
        "mean_three_class_iou": None,
        "reason": "Source background includes cotton and soil; no separate crop ground truth.",
        "scenes": rows,
        "seconds": time.monotonic() - started,
        "limits": [
            "One cotton field/flight; overlapping images are correlated, not 201 independent fields.",
            "Labeled subset is weed-positive; 165 unmasked images excluded, no synthetic negatives.",
            "No Indiana corn/soybean accuracy established.",
        ],
    }
    (output / "metrics.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    return report
