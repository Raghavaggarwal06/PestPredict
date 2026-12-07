"""WeedRx SegFormer models (trained on Kaggle) behind PestPredict's existing checkpoint interface.

PestPredict turns the weed probability into a mask with a 0.5 threshold, and several places freeze 0.5.
WeedRx models are calibrated to their own thresholds (for example 0.72 for the accurate model, chosen on
WeedsGalore validation data). `CalibratedWeedModel` rescales each member's weed probability so that
0.5 means exactly "this member's calibrated threshold":

    p <  t  ->  0.5 * p / t
    p >= t  ->  0.5 + 0.5 * (p - t) / (1 - t)

With two members (recall + accurate, "safe" mode) the higher rescaled score wins, so a pixel passes 0.5
when EITHER model flags it. The forward pass returns 3-class log-probabilities whose softmax weed channel
equals that score, so `predict_array`, `predict_raster`, evaluation and the Dhyan demo work unchanged.

A WeedRx checkpoint is a small JSON manifest (written by scripts/import_weedrx.py) listing member files.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)
FORMAT = "weedrx-manifest"


class InputAdapter(nn.Module):
    """Same layer as in WeedRx training: maps N bands to 3 channels for the pretrained encoder."""

    def __init__(self, in_channels: int):
        super().__init__()
        self.conv = nn.Conv2d(in_channels, 3, 1, bias=True)

    def forward(self, x):
        return self.conv(x)


class WeedNet(nn.Module):
    """Identical module layout to weedrx/model.py so trained state_dicts load without renaming."""

    def __init__(self, arch="segformer", encoder="mit_b2", in_channels=3, num_classes=3):
        super().__init__()
        try:
            import segmentation_models_pytorch as smp
        except ImportError as e:  # keep the U-Net path working without the extra package
            raise ImportError(
                "WeedRx models need segmentation-models-pytorch: pip install 'segmentation-models-pytorch>=0.4,<1'"
            ) from e
        archs = {"segformer": getattr(smp, "Segformer", None), "upernet": getattr(smp, "UPerNet", None),
                 "deeplabv3plus": smp.DeepLabV3Plus, "unetplusplus": smp.UnetPlusPlus}
        cls = archs.get(arch)
        if cls is None:
            raise ValueError(f"{arch} is not available in segmentation-models-pytorch {smp.__version__}")
        self.net = cls(encoder_name=encoder, encoder_weights=None, in_channels=3, classes=num_classes)
        self.adapter = InputAdapter(in_channels) if in_channels != 3 else nn.Identity()
        self.register_buffer("mean", torch.tensor(IMAGENET_MEAN).view(1, 3, 1, 1))
        self.register_buffer("std", torch.tensor(IMAGENET_STD).view(1, 3, 1, 1))

    def forward(self, x):
        out = self.net((self.adapter(x) - self.mean) / self.std)
        if out.shape[-2:] != x.shape[-2:]:
            out = F.interpolate(out, size=x.shape[-2:], mode="bilinear", align_corners=False)
        return out


def calibrate(prob: torch.Tensor, threshold: float) -> torch.Tensor:
    t = min(max(float(threshold), 1e-4), 1 - 1e-4)
    return torch.where(prob < t, 0.5 * prob / t, 0.5 + 0.5 * (prob - t) / (1 - t))


class CalibratedWeedModel(nn.Module):
    def __init__(self, members: list[tuple[nn.Module, float]]):
        super().__init__()
        if not members:
            raise ValueError("A WeedRx manifest needs at least one member model")
        self.nets = nn.ModuleList([m for m, _ in members])
        self.thresholds = [float(t) for _, t in members]

    def forward(self, x):
        best, crop_share = None, None
        for net, t in zip(self.nets, self.thresholds):
            p = net(x).float().softmax(1)
            s = calibrate(p[:, 2], t)
            if best is None:
                best = s
                crop_share = p[:, 1] / (p[:, 0] + p[:, 1]).clamp_min(1e-6)  # keep soil/crop split of member 1
            else:
                best = torch.maximum(best, s)
        s = best.clamp(1e-6, 1 - 1e-6)
        rest = 1 - s
        probs = torch.stack([rest * (1 - crop_share), rest * crop_share, s], 1).clamp_min(1e-12)
        return probs.log()  # softmax(log p) == p


def file_sha256(path) -> str:
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def load_member(path, device="cpu"):
    info = torch.load(path, map_location="cpu", weights_only=True)
    mcfg = info["cfg"]["model"]
    net = WeedNet(mcfg.get("arch", "segformer"), mcfg.get("encoder", "mit_b2"), len(info["bands"]),
                  mcfg.get("num_classes", 3))
    net.load_state_dict({k: v.float() for k, v in info["state_dict"].items()})
    return net.to(device).eval(), info


def is_manifest(path) -> bool:
    path = Path(path)
    if path.suffix.lower() != ".json" or not path.is_file():
        return False
    try:
        return json.loads(path.read_text()).get("format") == FORMAT
    except (ValueError, OSError):
        return False


def load_manifest(path, device="cpu"):
    """Returns (model, checkpoint-like dict) in the shape PestPredict's load_checkpoint returns."""
    path = Path(path)
    manifest = json.loads(path.read_text())
    members = []
    for m in manifest["members"]:
        member_path = path.parent / m["file"]
        if m.get("sha256") and file_sha256(member_path) != m["sha256"]:
            raise RuntimeError(f"{member_path.name} changed since import; rerun scripts/import_weedrx.py")
        net, info = load_member(member_path, device)
        if info["bands"] != manifest["config"]["bands"]:
            raise ValueError("All WeedRx members must use the same bands")
        members.append((net, info["thresholds"]["pixel"]))
    model = CalibratedWeedModel(members).to(device).eval()
    checkpoint = {
        "config": manifest["config"],
        "provenance": manifest.get("provenance"),
        "epoch": manifest.get("epoch"),
        "weedrx": {k: v for k, v in manifest.items() if k not in ("config", "provenance")},
    }
    return model, checkpoint


def find_default(root) -> Path | None:
    """models/weedrx/<mode>.json written by scripts/import_weedrx.py, preferring 'safe'."""
    folder = Path(root) / "models" / "weedrx"
    for name in ("safe.json", "recall.json", "accurate.json"):
        if is_manifest(folder / name):
            return folder / name
    return None


def available(root) -> dict[str, Path]:
    folder = Path(root) / "models" / "weedrx"
    out = {}
    for name in ("safe", "recall", "accurate"):
        if is_manifest(folder / f"{name}.json"):
            out[name] = folder / f"{name}.json"
    return out
