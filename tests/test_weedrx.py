import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import torch
from torch import nn

from pestpredict.inference import predict_array
from pestpredict.models import load_checkpoint
from pestpredict.weedrx import CalibratedWeedModel, calibrate, is_manifest

ROOT = Path(__file__).resolve().parents[1]


class Fixed(nn.Module):
    """Returns logits whose softmax weed probability is a constant."""

    def __init__(self, weed):
        super().__init__()
        self.weed = weed

    def forward(self, x):
        b, _, h, w = x.shape
        p = torch.tensor([(1 - self.weed) / 2, (1 - self.weed) / 2, self.weed]).log()
        return p.view(1, 3, 1, 1).expand(b, 3, h, w)


def test_calibration_maps_threshold_to_half():
    p = torch.tensor([0.0, 0.36, 0.72, 0.86, 1.0])
    s = calibrate(p, 0.72)
    assert torch.allclose(s, torch.tensor([0.0, 0.25, 0.5, 0.75, 1.0]), atol=1e-5)


def test_safe_mode_flags_if_either_member_fires():
    x = torch.zeros(1, 3, 8, 8)
    quiet = CalibratedWeedModel([(Fixed(0.30), 0.40), (Fixed(0.50), 0.80)])  # both below threshold
    loud = CalibratedWeedModel([(Fixed(0.30), 0.40), (Fixed(0.90), 0.80)])  # accurate member fires
    assert quiet(x).softmax(1)[0, 2, 0, 0] < 0.5
    assert loud(x).softmax(1)[0, 2, 0, 0] > 0.5
    assert torch.allclose(loud(x).softmax(1).sum(1), torch.ones(1, 8, 8), atol=1e-5)


def test_unet_checkpoint_still_loads():
    model, ckpt = load_checkpoint(ROOT / "samples/model/unet_rgb.pt")
    assert ckpt["config"]["bands"] == ["R", "G", "B"] and not is_manifest(ROOT / "samples/model/unet_rgb.pt")


def test_import_and_run_weedrx(tmp_path):
    pytest.importorskip("segmentation_models_pytorch")
    from pestpredict.weedrx import WeedNet

    # A tiny untrained model saved in the exact format WeedRx training exports.
    net = WeedNet("segformer", "mit_b0", 3)
    export = {"state_dict": net.state_dict(), "bands": ["R", "G", "B"], "model_gsd_m": 0.0025, "patch": 256,
              "cfg": {"model": {"arch": "segformer", "encoder": "mit_b0"}}, "profile": "recall",
              "thresholds": {"pixel": 0.3, "cell": 0.2}, "metrics": {"validation": None, "test": None}}
    src = tmp_path / "model_recall_rgb.pt"
    torch.save(export, src)
    out = tmp_path / "weedrx"
    subprocess.run([sys.executable, str(ROOT / "scripts/import_weedrx.py"), "--recall", str(src),
                    "--accurate", str(src), "--out", str(out)], check=True)
    for mode in ("safe", "recall", "accurate"):
        assert is_manifest(out / f"{mode}.json")
    manifest = json.loads((out / "safe.json").read_text())
    assert len(manifest["members"]) == 2 and manifest["config"]["threshold"] == 0.5
    assert manifest["provenance"]["split_sha256"]["test"]

    model, ckpt = load_checkpoint(out / "safe.json")
    assert ckpt["config"]["weed_class"] == 2 and ckpt["provenance"]["scenes"]["test"]
    image = np.random.default_rng(0).random((3, 300, 280), dtype=np.float32)
    valid = np.ones((300, 280), bool)
    p = predict_array(model, image, valid, torch.device("cpu"), 256, 64)
    assert p.shape == (300, 280) and np.isfinite(p).all() and 0 <= p.min() and p.max() <= 1

    # float16 storage must not change predictions meaningfully
    full = WeedNet("segformer", "mit_b0", 3)
    full.load_state_dict(export["state_dict"])
    x = torch.from_numpy(image[None, :, :256, :256])
    ref = calibrate(full(x).softmax(1)[:, 2], 0.3)
    single, _ = load_checkpoint(out / "recall.json")
    got = single(x).softmax(1)[:, 2]
    assert (got - ref).abs().max() < 5e-3
