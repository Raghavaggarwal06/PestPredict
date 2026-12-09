"""Explicit local candidate selection; never promote or expose models on the host."""

import hashlib
import json
from pathlib import Path

from .hosting import hosted_mode

BASELINE_LABEL = "U-Net RGB · epoch 19 · frozen baseline"


def model_options(root, hosted=None):
    root = Path(root)
    options = {BASELINE_LABEL: root / "samples/model/unet_rgb.pt"}
    is_hosted = hosted_mode() if hosted is None else hosted
    if is_hosted:
        return options
    comparison = root / "research/multidata/comparison.json"
    if not comparison.is_file():
        return options
    report = json.loads(comparison.read_text())
    for role in ("B", "C", "C2"):
        info = report.get("models", {}).get(role, {})
        if info.get("numerical_candidate_gate") is not True:
            continue
        path = root / f"results/multidata_{role}_v1/best.pt"
        if not path.is_file():
            continue
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != info.get("checkpoint", {}).get("sha256"):
            continue
        options[f"U-Net RGB · {role} · local research candidate"] = path
    return options
