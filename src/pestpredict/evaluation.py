from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import torch

from .inference import predict_array
from .metrics import confusion, summarize
from .models import load_checkpoint, select_device
from .preprocessing import read_scene, IGNORE
from .visualization import comparison


def vegetation_baseline(image):
    """Fixed normalized excess-green >0.1. Detects vegetation, including crops."""
    r, g, b = image[:3]
    total = np.maximum(r + g + b, 1e-6)
    return (2 * g - r - b) / total > 0.1


def evaluate(prepared, checkpoint, output, split="test", raw_root=None, threshold=None, device="auto"):
    torch.set_num_threads(4)
    device = select_device(device)
    model, ckpt = load_checkpoint(checkpoint, device)
    cfg = ckpt["config"]
    manifest = json.loads((Path(prepared) / "manifest.json").read_text())
    if manifest["split_sha256"] != ckpt["provenance"]["split_sha256"]:
        raise ValueError("Checkpoint and evaluation split provenance mismatch")
    if manifest["bands"] != cfg["bands"]:
        raise ValueError("Checkpoint and evaluation bands mismatch")
    if split not in ("val", "test"):
        raise ValueError("Evaluation requires held-out val or test")
    scenes = manifest["scenes"][split]
    if set(scenes) & set(ckpt["provenance"]["scenes"]["train"]):
        raise ValueError("Training scene leakage detected")
    threshold = cfg["threshold"] if threshold is None else threshold
    if not 0 <= threshold <= 1:
        raise ValueError("Threshold outside [0,1]")
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    if (out / "metrics.json").exists():
        raise FileExistsError("Evaluation exists; choose a new output directory")
    (out / "examples").mkdir(exist_ok=True)
    root = Path(raw_root or manifest["root"])
    overall, baseline = np.zeros((2, 2), np.int64), np.zeros((2, 2), np.int64)
    records = []
    for scene in scenes:
        image, truth = read_scene(root, scene, tuple(cfg["bands"]))
        valid = truth != IGNORE
        probability = predict_array(model, image, valid, device, cfg["patch_size"], cfg["overlap"])
        matrix = confusion(truth == 2, probability >= threshold, valid)
        base_matrix = confusion(truth == 2, vegetation_baseline(image), valid)
        overall += matrix
        baseline += base_matrix
        record = dict(scene=scene, **summarize(matrix))
        records.append(record)
        comparison(
            image,
            truth,
            probability,
            out / "examples" / f"{scene}.png",
            threshold,
            title=f"Held-out {split} scene: {scene}",
        )
        print(f"{scene}: IoU={record['iou']}", flush=True)
    representative = {}
    for name, row, col in [
        ("most_true_positive_pixels", 1, 1),
        ("most_false_positive_pixels", 0, 1),
        ("most_missed_weed_pixels", 1, 0),
    ]:
        chosen = max(records, key=lambda r: r["confusion_matrix"][row][col])
        representative[name] = {
            "scene": chosen["scene"],
            "pixels": chosen["confusion_matrix"][row][col],
            "image": f"examples/{chosen['scene']}.png",
        }
    report = {
        "dataset": "WeedsGalore",
        "split": split,
        "scene_count": len(scenes),
        "split_strategy": manifest["split_strategy"],
        "checkpoint_epoch": ckpt["epoch"],
        "model_identifier": hashlib.file_digest(Path(checkpoint).open("rb"), "sha256").hexdigest(),
        "threshold": threshold,
        "model": summarize(overall),
        "vegetation_baseline": summarize(baseline),
        "baseline_definition": "normalized excess green (2G-R-B)/(R+G+B)>0.1; vegetation, NOT crop/weed classification",
        "scene_metrics": records,
        "representative_examples": representative,
        "aggregation": "pixel confusion counts over every valid pixel of every source scene exactly once after overlap blending",
        "limitations": [
            "single German maize field; spatial holdout, not independent-field validation",
            "no PIX4D comparison",
            "labels on raw scene crops, not orthomosaics",
        ],
    }
    (out / "metrics.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5, 4))
    ax.imshow(overall, cmap="Blues")
    for (r, c), v in np.ndenumerate(overall):
        ax.text(c, r, f"{v:,}", ha="center", va="center")
    ax.set(
        xticks=[0, 1],
        yticks=[0, 1],
        xticklabels=["Non-weed", "Weed"],
        yticklabels=["Non-weed", "Weed"],
        xlabel="Predicted",
        ylabel="Ground truth",
        title=f"{split}: full-set weed confusion matrix",
    )
    fig.tight_layout()
    fig.savefig(out / "confusion_matrix.png")
    plt.close(fig)
    return report
