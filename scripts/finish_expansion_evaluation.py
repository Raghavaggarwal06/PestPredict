"""Evaluate preregistered legacy comparators and unchanged diagnostic sets after lock.

Only numeric, coordinate-free reports are copied to research/. Full images,
probabilities and visual comparisons stay in ignored local results/.
"""

from __future__ import annotations
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
import torch
from pestpredict.expansion_models import load_research_checkpoint
from pestpredict.expansion_training import evaluate_checkpoint, require_test_lock
from pestpredict.models import select_device
from pestpredict.multidata import fingerprint, read_cofly_binary
from pestpredict.multitraining import predict_classes, score_records
from pestpredict.metrics import confusion, summarize


def diagnostic(checkpoint, name):
    dest = Path(f"results/expansion_{name}_legacy")
    dest.mkdir(parents=True, exist_ok=True)
    require_test_lock(checkpoint, "data/processed/expansion-v1/manifest.json")
    device = select_device("auto")
    torch.set_num_threads(4)
    model, info = load_research_checkpoint(checkpoint, device)
    roots = {"weedsgalore": "data/raw/weedsgalore-dataset", "weedmap": "data/raw/weedmap/RedEdge"}
    old = json.loads(Path("data/processed/multidata-v4/manifest.json").read_text())
    rows = [r for r in old["scenes"] if r["source"] == "weedsgalore" and r["split"] == "test"]
    path = dest / "weedsgalore.json"
    if not path.exists():
        result = score_records(model, rows, roots, device, info["config"], inference_batch=8)
        result.update(
            checkpoint_sha256=fingerprint(checkpoint),
            device=str(device),
            scope="Legacy within-training-field spatial holdout,not independent-field test",
            threshold=0.5,
        )
        path.write_text(json.dumps(result, indent=2))
    Path(f"research/expansion/{name}_weedsgalore_legacy.json").write_text(path.read_text())
    path = dest / "cofly.json"
    if not path.exists():
        records = json.loads(Path("data/processed/multidata-v4/cofly_holdout.local.json").read_text())
        matrix = np.zeros((2, 2), np.int64)
        scenes = []
        start = time.monotonic()
        examples = dest / "cofly_examples"
        examples.mkdir(exist_ok=True)
        for i, row in enumerate(records):
            image, truth = read_cofly_binary(row, "data/raw/cofly/CoFly-WeedDB")
            valid = np.ones(truth.shape, bool)
            p = predict_classes(model, image, valid, device, batch_size=8)
            m = confusion(truth, p[2] >= 0.5, valid)
            matrix += m
            scenes.append(dict(id=row["id"], **summarize(m)))
            if i in (0, len(records) // 2, len(records) - 1):
                np.savez_compressed(
                    examples / f"cofly_{row['id']}.npz",
                    rgb=image,
                    target=truth.astype(np.uint8) * 2,
                    probability=p,
                )
            if (i + 1) % 50 == 0:
                print(name, "CoFly", i + 1, "/", len(records), flush=True)
        result = summarize(matrix)
        tn, fp, fn, tp = matrix.ravel().tolist()
        result.update(
            false_positive_rate=fp / (tn + fp),
            false_negative_rate=fn / (tp + fn),
            crop_iou=None,
            mean_iou=None,
            crop_false_positive_rate=None,
        )
        report = dict(
            binary=result,
            scenes=scenes,
            checkpoint_sha256=fingerprint(checkpoint),
            device=str(device),
            threshold=0.5,
            images=len(records),
            independent_fields=1,
            scope="Previously inspected CoFly aerial diagnostic;not freshblindtest;weed/nonweedonly",
            seconds=time.monotonic() - start,
        )
        path.write_text(json.dumps(report, indent=2))
    Path(f"research/expansion/{name}_cofly_legacy.json").write_text(path.read_text())
    print("Completed legacy diagnostics", name, flush=True)


def main():
    public = Path("research/expansion")
    lock = json.loads((public / "locked_models.json").read_text())
    models = dict(lock["models"])
    extras = json.loads((public / "additional_locked_models.json").read_text())["models"]
    models.update(extras)
    for name, item in extras.items():
        if fingerprint(item["path"]) != item["sha256"]:
            raise ValueError("Legacy comparator changed")
        for split in ["val", "test"]:
            dest = Path(f"results/expansion_{name}_{split}_native")
            if not (dest / "metrics.json").exists():
                evaluate_checkpoint(item["path"], split, dest)
            (public / f"{name}_{split}_native.json").write_text((dest / "metrics.json").read_text())
    for name, item in models.items():
        diagnostic(item["path"], name)
    print("All additional locked evaluations complete", flush=True)


if __name__ == "__main__":
    main()
