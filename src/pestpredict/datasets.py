"""Preparation uses the authors' spatial split BEFORE patch generation."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import random

import numpy as np
import torch
from torch.utils.data import Dataset

from .preprocessing import IGNORE, pad_tile, read_scene, starts


def prepare(root, output, size=256, bands=("R", "G", "B")):
    root, output = Path(root), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    if (output / "manifest.json").exists():
        raise FileExistsError("Prepared dataset exists; choose a new output directory")
    splits, seen = {}, set()
    for split in ("train", "val", "test"):
        scenes = (root / "splits" / f"{split}.txt").read_text().splitlines()
        if not scenes or len(scenes) != len(set(scenes)) or seen.intersection(scenes):
            raise ValueError("Empty, duplicated, or overlapping source scene split")
        seen.update(scenes)
        splits[split] = scenes
    all_scenes = {p.stem for p in root.glob("*/semantics/*.png")}
    if seen != all_scenes:
        raise ValueError("Official split must cover every labeled scene exactly once")
    manifest = {
        "version": 1,
        "dataset": "WeedsGalore",
        "root": str(root.resolve()),
        "bands": list(bands),
        "patch_size": size,
        "normalization": "dtype_max",
        "classes": ["background", "crop", "weed"],
        "ignore_index": IGNORE,
        "split_strategy": "authors spatial patches; repeat locations stay in one split; single field",
        "scenes": splits,
        "tiles": [],
        "split_sha256": {},
    }
    for split, scenes in splits.items():
        manifest["split_sha256"][split] = hashlib.sha256(
            (root / "splits" / f"{split}.txt").read_bytes()
        ).hexdigest()
        folder = output / split
        folder.mkdir(exist_ok=True)
        for scene in scenes:
            x, y = read_scene(root, scene, bands)
            for row in starts(y.shape[0], size):
                for col in starts(y.shape[1], size):
                    xx, yy = pad_tile(
                        x[:, row : row + size, col : col + size], y[row : row + size, col : col + size], size
                    )
                    if not np.any(yy != IGNORE):
                        continue
                    name = f"{split}/{scene}_{row}_{col}.npz"
                    np.savez_compressed(output / name, image=xx, mask=yy)
                    manifest["tiles"].append(
                        {"file": name, "scene": scene, "split": split, "row": row, "col": col}
                    )
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


class TileDataset(Dataset):
    def __init__(self, directory, split, augment=False):
        self.root = Path(directory)
        self.manifest = json.loads((self.root / "manifest.json").read_text())
        self.entries = [r for r in self.manifest["tiles"] if r["split"] == split]
        if not self.entries:
            raise ValueError(f"No tiles in {split}")
        self.augment = augment

    def __len__(self):
        return len(self.entries)

    def __getitem__(self, index):
        with np.load(self.root / self.entries[index]["file"]) as d:
            x, y = d["image"].copy(), d["mask"].copy()
        if self.augment:
            k = random.randrange(4)
            x, y = np.rot90(x, k, axes=(1, 2)), np.rot90(y, k)
            if random.random() < 0.5:
                x, y = x[:, :, ::-1], y[:, ::-1]
            # Shared geometric transforms; intensity augmentation only touches inputs.
            x = np.clip(x * random.uniform(0.9, 1.1), 0, 1)
        return torch.from_numpy(np.ascontiguousarray(x)), torch.from_numpy(np.ascontiguousarray(y)).long()
