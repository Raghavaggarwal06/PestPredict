"""Model loading. The frozen baseline is a small U-Net trained from scratch; WeedRx SegFormer models
(see weedrx.py) load through the same load_checkpoint() call from a .json manifest."""

import torch
from torch import nn
from torch.nn import functional as F


def block(cin, cout):
    return nn.Sequential(
        nn.Conv2d(cin, cout, 3, padding=1),
        nn.GroupNorm(4, cout),
        nn.ReLU(inplace=True),
        nn.Conv2d(cout, cout, 3, padding=1),
        nn.GroupNorm(4, cout),
        nn.ReLU(inplace=True),
    )


class UNet(nn.Module):
    def __init__(self, in_channels=3, num_classes=3, base_channels=16):
        super().__init__()
        if base_channels < 4 or base_channels % 4:
            raise ValueError("base_channels must be a positive multiple of four")
        b = base_channels
        self.encoders = nn.ModuleList([block(in_channels, b), block(b, b * 2), block(b * 2, b * 4)])
        self.bridge = block(b * 4, b * 8)
        self.decoders = nn.ModuleList([block(b * 12, b * 4), block(b * 6, b * 2), block(b * 3, b)])
        self.head = nn.Conv2d(b, num_classes, 1)

    def forward(self, x):
        skips = []
        for enc in self.encoders:
            x = enc(x)
            skips.append(x)
            x = F.max_pool2d(x, 2)
        x = self.bridge(x)
        for dec, skip in zip(self.decoders, reversed(skips)):
            x = F.interpolate(x, size=skip.shape[-2:], mode="bilinear", align_corners=False)
            x = dec(torch.cat([x, skip], dim=1))
        return self.head(x)


def select_device(requested="auto"):
    if requested == "auto":
        if torch.cuda.is_available():
            return torch.device("cuda")
        return torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    if requested not in ("cpu", "mps", "cuda"):
        raise ValueError("Use auto, cpu, mps or cuda")
    if requested == "mps" and not torch.backends.mps.is_available():
        raise RuntimeError(
            "MPS unavailable in this process. Use --device cpu or run in a GPU-accessible terminal."
        )
    if requested == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable in this process. Use --device cpu.")
    return torch.device(requested)


def load_checkpoint(path, device="cpu"):
    from .weedrx import is_manifest, load_manifest

    if is_manifest(path):  # WeedRx SegFormer manifest (scripts/import_weedrx.py)
        return load_manifest(path, device)
    # weights_only limits the deserialization surface. Still use trusted local checkpoints.
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    cfg = checkpoint["config"]
    model = UNet(cfg["in_channels"], cfg["num_classes"], cfg["base_channels"])
    model.load_state_dict(checkpoint["model"])
    model.to(device).eval()
    return model, checkpoint
