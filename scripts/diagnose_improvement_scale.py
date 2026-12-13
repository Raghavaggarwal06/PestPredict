"""Prediction-independent scale diagnostic on existing validation labels only."""

import sys
import pathlib
import json
import time

sys.path.insert(0, "src")
import cv2
import numpy as np
import torch
from pestpredict.expansion_data import read_expansion
from pestpredict.models import load_checkpoint, select_device
from pestpredict.multitraining import predict_classes
from pestpredict.metrics import confusion
from pestpredict.expansion_training import complete_metrics

m = json.load(open("research/expansion/dataset_manifest.json"))
rows = [r for r in m["scenes"] if r["split"] == "val"]
# Prediction-independent diagnostic: first5images per complete validationfield.
rows = [r for r in rows if r["id"] in ["1", "2", "3", "4", "5"]]
torch.set_num_threads(4)
device = select_device("auto")
model, info = load_checkpoint("results/multidata_B_v1/best.pt", device)
results = []
for factor in [1.0, 0.5, 0.25, 0.16]:
    groups = {}
    start = time.monotonic()
    for row in rows:
        x, y = read_expansion(row)
        h, w = y.shape
        valid = y != 255
        xx = cv2.resize(
            x.transpose(1, 2, 0),
            (max(1, round(w * factor)), max(1, round(h * factor))),
            interpolation=cv2.INTER_AREA,
        ).transpose(2, 0, 1)
        vv = cv2.resize(
            valid.astype(np.uint8), (xx.shape[2], xx.shape[1]), interpolation=cv2.INTER_NEAREST
        ).astype(bool)
        p = predict_classes(model, xx, vv, device, batch_size=8)
        p = np.stack([cv2.resize(np.nan_to_num(a, nan=0), (w, h), interpolation=cv2.INTER_LINEAR) for a in p])
        p /= np.maximum(p.sum(0), 1e-8)
        b = confusion(y == 2, p[2] >= 0.5, valid)
        pred = p.argmax(0)
        s = np.bincount(3 * y[valid].astype(int) + pred[valid], minlength=9).reshape(3, 3)
        key = row["source"]
        g = groups.setdefault(key, [np.zeros((2, 2), np.int64), np.zeros((3, 3), np.int64), 0, 0])
        g[0] += b
        g[1] += s
        g[2] += int(((y == 1) & (p[2] >= 0.5)).sum())
        g[3] += int((y == 1).sum())
    result = {
        "factor": factor,
        "known_input_gsd_m": 0.0004,
        "effective_gsd_m": 0.0004 / factor,
        "fields": {k: complete_metrics(*v) for k, v in groups.items()},
        "seconds": time.monotonic() - start,
    }
    results.append(result)
    print(json.dumps(result), flush=True)
pathlib.Path("results/improvement_scale_diagnostic.json").write_text(
    json.dumps(
        {
            "scope": "First5 filename IDs per existing validationfield;diagnostic only;no test labels;not finalselection",
            "results": results,
        },
        indent=2,
    )
)
