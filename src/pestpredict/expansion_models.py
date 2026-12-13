"""Research-only ResNet-18 encoder U-Net; deployment/default loader is unchanged.

Architecture implemented here using the standard residual equations. Encoder
parameters come from the official PyTorch ImageNet ResNet-18 checkpoint, whose
source and full digest are recorded by the experiment. No torchvision dependency.
"""

from __future__ import annotations
import torch
from torch import nn
from torch.nn import functional as F
from .models import block


class ResidualBlock(nn.Module):
    def __init__(self, cin, cout, stride=1):
        super().__init__()
        self.conv1 = nn.Conv2d(cin, cout, 3, stride, 1, bias=False)
        self.bn1 = nn.BatchNorm2d(cout)
        self.relu = nn.ReLU(inplace=True)
        self.conv2 = nn.Conv2d(cout, cout, 3, 1, 1, bias=False)
        self.bn2 = nn.BatchNorm2d(cout)
        self.downsample = (
            nn.Sequential(nn.Conv2d(cin, cout, 1, stride, bias=False), nn.BatchNorm2d(cout))
            if stride != 1 or cin != cout
            else None
        )

    def forward(self, x):
        identity = x if self.downsample is None else self.downsample(x)
        return self.relu(self.bn2(self.conv2(self.relu(self.bn1(self.conv1(x))))) + identity)


class ResNet18Encoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.conv1 = nn.Conv2d(3, 64, 7, 2, 3, bias=False)
        self.bn1 = nn.BatchNorm2d(64)
        self.relu = nn.ReLU(inplace=True)
        self.maxpool = nn.MaxPool2d(3, 2, 1)
        self.layer1 = nn.Sequential(ResidualBlock(64, 64), ResidualBlock(64, 64))
        self.layer2 = nn.Sequential(ResidualBlock(64, 128, 2), ResidualBlock(128, 128))
        self.layer3 = nn.Sequential(ResidualBlock(128, 256, 2), ResidualBlock(256, 256))
        self.layer4 = nn.Sequential(ResidualBlock(256, 512, 2), ResidualBlock(512, 512))

    def forward(self, x):
        stem = self.relu(self.bn1(self.conv1(x)))
        a = self.layer1(self.maxpool(stem))
        b = self.layer2(a)
        c = self.layer3(b)
        d = self.layer4(c)
        return [stem, a, b, c, d]


class PretrainedUNet(nn.Module):
    def __init__(self, weights=None):
        super().__init__()
        self.encoder = ResNet18Encoder()
        if weights:
            state = torch.load(weights, map_location="cpu", weights_only=True)
            state = {k: v for k, v in state.items() if not k.startswith("fc.")}
            self.encoder.load_state_dict(state, strict=True)
        self.decoder = nn.ModuleList(
            [block(512 + 256, 128), block(128 + 128, 64), block(64 + 64, 32), block(32 + 64, 24)]
        )
        self.final = block(24, 16)
        self.head = nn.Conv2d(16, 3, 1)
        self.register_buffer("mean", torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1))
        self.register_buffer("std", torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1))

    def train(self, mode=True):
        super().train(mode)
        # Small source-balanced batches must not overwrite ImageNet BN statistics.
        for module in self.encoder.modules():
            if isinstance(module, nn.BatchNorm2d):
                module.eval()
        return self

    def forward(self, x):
        size = x.shape[-2:]
        skips = self.encoder((x - self.mean) / self.std)
        y = skips[-1]
        for decoder, skip in zip(self.decoder, reversed(skips[:-1])):
            y = F.interpolate(y, size=skip.shape[-2:], mode="bilinear", align_corners=False)
            y = decoder(torch.cat([y, skip], 1))
        return self.head(self.final(F.interpolate(y, size=size, mode="bilinear", align_corners=False)))


def load_research_checkpoint(path, device="cpu"):
    from .models import load_checkpoint

    ckpt = torch.load(path, map_location="cpu", weights_only=True)
    architecture = ckpt["config"].get("architecture", "unet")
    if architecture == "unet":
        return load_checkpoint(path, device)
    if architecture != "resnet18_unet":
        raise ValueError("Unsupported research architecture")
    model = PretrainedUNet()
    model.load_state_dict(ckpt["model"], strict=True)
    return model.to(device).eval(), ckpt
