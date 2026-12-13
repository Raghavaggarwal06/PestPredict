"""Isolate storage quantization on fixed legacy validation scenes, never test tuning."""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
import torch
from pestpredict.models import load_checkpoint
from pestpredict.multidata import read_record, fingerprint
from pestpredict.multitraining import predict_classes
from pestpredict.metrics import confusion, summarize


def main():
    torch.set_num_threads(4)
    rows = json.loads(Path("data/processed/multidata-v4/manifest.json").read_text())["scenes"]
    val = sorted(
        [r for r in rows if r["source"] == "weedsgalore" and r["split"] == "val"], key=lambda r: r["id"]
    )
    chosen = []
    for date in sorted({r["id"][:10] for r in val}):
        chosen.append(next(r for r in val if r["id"].startswith(date)))
    model, _ = load_checkpoint("results/multidata_B_v1/best.pt")
    matrices = [np.zeros((2, 2), np.int64), np.zeros((2, 2), np.int64)]
    reports = []
    for r in chosen:
        x, y = read_record(r, {"weedsgalore": "data/raw/weedsgalore-dataset"})
        valid = y != 255
        u8 = np.rint(np.clip(x, 0, 1) * 255).astype(np.uint8).astype(np.float32) / 255
        a = predict_classes(model, x, valid, torch.device("cpu"))
        b = predict_classes(model, u8, valid, torch.device("cpu"))
        for m, p in zip(matrices, [a, b]):
            m += confusion(y == 2, p[2] >= 0.5, valid)
        reports.append(
            dict(
                id=r["id"],
                max_input_error=float(abs(x - u8).max()),
                mean_absolute_weed_probability_difference=float(np.nanmean(abs(a[2] - b[2]))),
                threshold_disagreement_pixels=int(((a[2] >= 0.5) != (b[2] >= 0.5))[valid].sum()),
            )
        )
    report = dict(
        checkpoint_sha256=fingerprint("results/multidata_B_v1/best.pt"),
        selection="One filename-order validation scene per acquisition date;no test scenes or tuning",
        comparison="Same normalized physical image, originaluint16 scaling versus8bit round-trip quantization;validityheldfixed",
        native_uint16=summarize(matrices[0]),
        quantized_uint8=summarize(matrices[1]),
        scenes=reports,
        interpretation="Isolates quantization only;does not isolate crop,sensor spectralresponse,GSD,soil,stage,weather or geographicdomainshift. No calibration or per-image stretch fitted.",
    )
    Path("research/expansion/normalization_control.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
