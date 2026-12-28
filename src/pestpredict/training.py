from __future__ import annotations

import hashlib
import json
from pathlib import Path
import random
import time

import numpy as np
import torch
from torch.nn import functional as F
from torch.utils.data import DataLoader

from .datasets import TileDataset
from .metrics import summarize
from .models import UNet, select_device
from .preprocessing import IGNORE


def segmentation_loss(logits, target, weights=None, dice_weight=0.5):
    valid = target != IGNORE
    if not valid.any():
        return logits.sum() * 0
    ce = F.cross_entropy(logits, target, weight=weights, ignore_index=IGNORE)
    probability = logits.softmax(1)[:, 2]
    truth = (target == 2).float()
    p, t = probability[valid], truth[valid]
    dice = 1 - (2 * (p * t).sum() + 1) / (p.sum() + t.sum() + 1)
    return ce + dice_weight * dice


def train(data, output, cfg):
    random.seed(cfg["seed"])
    np.random.seed(cfg["seed"])
    torch.manual_seed(cfg["seed"])
    torch.set_num_threads(cfg.get("num_threads", 4))
    device = select_device(cfg.get("device", "auto"))
    print(f"Training device: {device}", flush=True)
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    if (out / "best.pt").exists():
        raise FileExistsError("Run already contains a checkpoint; choose a new output directory")
    train_ds, val_ds = TileDataset(data, "train", True), TileDataset(data, "val")
    manifest = train_ds.manifest
    if cfg["in_channels"] != len(manifest["bands"]) or cfg["bands"] != manifest["bands"]:
        raise ValueError("Config and prepared input bands disagree")
    if cfg["patch_size"] != manifest["patch_size"] or cfg["num_classes"] != 3:
        raise ValueError("Patch size mismatch or unsupported class configuration")
    cfg = dict(cfg, normalization=manifest["normalization"])
    counts = np.zeros(3, np.int64)
    for _, target in train_ds:
        counts += np.bincount(target.numpy()[target.numpy() != IGNORE], minlength=3)
    weights = 1 / np.sqrt(np.maximum(counts, 1) / counts.sum())
    weights /= weights.mean()
    weights_t = torch.tensor(weights, dtype=torch.float32, device=device)
    generator = torch.Generator().manual_seed(cfg["seed"])
    tr = DataLoader(train_ds, batch_size=cfg["batch_size"], shuffle=True, num_workers=0, generator=generator)
    va = DataLoader(val_ds, batch_size=cfg["batch_size"], num_workers=0)
    model = UNet(cfg["in_channels"], cfg["num_classes"], cfg["base_channels"]).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg["learning_rate"], weight_decay=cfg["weight_decay"])
    history, best, stale = [], float("inf"), 0
    provenance = {
        "prepared_manifest_sha256": hashlib.sha256((Path(data) / "manifest.json").read_bytes()).hexdigest(),
        "split_sha256": manifest["split_sha256"],
        "scenes": manifest["scenes"],
        "class_pixel_counts": counts.tolist(),
        "class_weights": weights.tolist(),
        "torch_version": str(torch.__version__),
        "device": str(device),
        "split_strategy": manifest["split_strategy"],
    }
    for epoch in range(1, cfg["epochs"] + 1):
        start = time.monotonic()
        model.train()
        train_sum, train_n = 0.0, 0
        for x, y in tr:
            x, y = x.to(device), y.to(device)
            opt.zero_grad(set_to_none=True)
            loss = segmentation_loss(model(x), y, weights_t, cfg["dice_weight"])
            if not torch.isfinite(loss):
                raise RuntimeError("Nonfinite training loss")
            loss.backward()
            opt.step()
            train_sum += loss.item() * len(x)
            train_n += len(x)
        model.eval()
        val_sum, val_n = 0.0, 0
        matrix = np.zeros((2, 2), np.int64)
        with torch.inference_mode():
            for x, y in va:
                x, y = x.to(device), y.to(device)
                logits = model(x)
                val_sum += segmentation_loss(logits, y, weights_t, cfg["dice_weight"]).item() * len(x)
                val_n += len(x)
                valid = y != IGNORE
                target = (y[valid] == 2).cpu().numpy().astype(int)
                pred = (logits.softmax(1)[:, 2][valid] >= cfg["threshold"]).cpu().numpy().astype(int)
                matrix += np.bincount(2 * target + pred, minlength=4).reshape(2, 2)
        record = {
            "epoch": epoch,
            "train_loss": train_sum / train_n,
            "val_loss": val_sum / val_n,
            "val_metrics": summarize(matrix),
            "seconds": time.monotonic() - start,
        }
        history.append(record)
        print(json.dumps(record), flush=True)
        (out / "history.json").write_text(json.dumps(history, indent=2))
        if record["val_loss"] < best:
            best, stale = record["val_loss"], 0
            torch.save(
                {
                    "model": model.cpu().state_dict(),
                    "config": cfg,
                    "epoch": epoch,
                    "provenance": provenance,
                    "validation_loss": best,
                },
                out / "best.pt",
            )
            model.to(device)
        else:
            stale += 1
        if stale >= cfg["patience"]:
            break
    (out / "run.json").write_text(
        json.dumps(
            {
                "config": cfg,
                "provenance": provenance,
                "best_validation_loss": best,
                "epochs_run": len(history),
            },
            indent=2,
        )
    )
    from .visualization import training_curve

    training_curve(history, out / "training_curve.png")
    return out / "best.pt"
