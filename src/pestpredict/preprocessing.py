"""Aligned raster reads, explicit band order, and fixed radiometric scaling."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import warnings

import numpy as np
from PIL import Image
import rasterio
from rasterio.enums import ColorInterp, MaskFlags
from rasterio.errors import NotGeoreferencedWarning
from rasterio.windows import Window

IGNORE = 255


def normalize(array: np.ndarray, scale: float | list[float] | None = None) -> np.ndarray:
    """CHW input; floats require an explicit scale (1 for unit reflectance)."""
    if scale is None:
        if array.dtype not in (np.dtype("uint8"), np.dtype("uint16")):
            raise ValueError(f"Explicit --scale required for {array.dtype}; no guessed reflectance range")
        scale = float(np.iinfo(array.dtype).max)
    divisor = np.asarray(scale, dtype=np.float32)
    if divisor.ndim == 1:
        if len(divisor) != array.shape[0]:
            raise ValueError("Scale count must match selected band count")
        divisor = divisor[:, None, None]
    if not np.isfinite(divisor).all() or np.any(divisor <= 0):
        raise ValueError("Normalization scales must be finite and positive")
    return np.clip(np.nan_to_num(array.astype(np.float32), nan=0, posinf=0, neginf=0) / divisor, 0, 1)


def starts(length: int, patch: int, overlap: int = 0) -> list[int]:
    if length <= 0 or patch < 16 or not 0 <= overlap < patch:
        raise ValueError("Positive image size, patch >=16, and 0 <= overlap < patch required")
    if overlap == 0:
        return list(range(0, length, patch))
    values = list(range(0, max(1, length - patch + 1), patch - overlap))
    last = max(0, length - patch)
    if values[-1] != last:
        values.append(last)
    return values


def pad_tile(image: np.ndarray, mask: np.ndarray, size: int):
    c, h, w = image.shape
    if mask.shape != (h, w) or h > size or w > size:
        raise ValueError("Image/mask alignment or patch size mismatch")
    x = np.zeros((c, size, size), np.float32)
    y = np.full((size, size), IGNORE, np.uint8)
    x[:, :h, :w], y[:h, :w] = image, mask
    return x, y


def read_scene(root: Path, scene: str, bands=("R", "G", "B")):
    images = []
    for band in bands:
        with Image.open(root / scene[:10] / "images" / f"{scene}_{band}.png") as im:
            array = np.asarray(im)
        if array.ndim != 2:
            raise ValueError("Expected aligned single-band images")
        images.append(normalize(array[None])[0])
    x = np.stack(images)
    with Image.open(root / scene[:10] / "semantics" / f"{scene}.png") as im:
        raw = np.asarray(im)
    if raw.shape != x.shape[1:] or not np.isin(raw, [0, 1, 2, 3, 4, 5, IGNORE]).all():
        raise ValueError(f"Unexpected label encoding/alignment for {scene}")
    # Verified official loader: 0 background, 1 maize, 2..5 weed species.
    y = raw.copy().astype(np.uint8)
    y[(raw >= 2) & (raw <= 5)] = 2
    valid = np.any(x != 0, axis=0) & np.isfinite(x).all(axis=0)
    y[~valid] = IGNORE
    return x, y


@dataclass
class RasterInput:
    path: str | Path
    bands: tuple[int, ...] = (1, 2, 3)
    scale: float | list[float] | None = None
    exclude_black: bool = True
    invalid_value: float | None = None

    def __enter__(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", NotGeoreferencedWarning)
            self.ds = rasterio.open(self.path)
        if not self.bands or min(self.bands) < 1 or max(self.bands) > self.ds.count:
            self.ds.close()
            raise ValueError("Selected 1-based bands do not exist in input")
        if len(set(self.bands)) != len(self.bands):
            self.ds.close()
            raise ValueError("Duplicate input bands are not allowed")
        if any(self.ds.colorinterp[i - 1] == ColorInterp.alpha for i in self.bands):
            self.ds.close()
            raise ValueError("An alpha channel cannot be a model input band")
        return self

    def __exit__(self, *_):
        self.ds.close()

    @property
    def georeferenced(self):
        t = self.ds.transform
        return self.ds.crs is not None and not t.is_identity and abs(t.a * t.e - t.b * t.d) > 0

    def read(self, window: Window | None = None):
        raw = self.ds.read(self.bands, window=window)
        alpha = [i for i, ci in enumerate(self.ds.colorinterp, 1) if ci == ColorInterp.alpha]
        if alpha:
            # Coverage alpha takes precedence over colliding per-channel nodata
            # tags (e.g. Terra's nodata=0 plus opaque RGB values [0, 80, 40]).
            # Explicit dataset masks still restrict coverage; never infer their
            # validity from a synthesized per-channel nodata mask.
            valid = np.ones(raw.shape[1:], dtype=bool)
            for i in alpha:
                valid &= self.ds.read(i, window=window) > 0
            for i in self.bands:
                flags = self.ds.mask_flag_enums[i - 1]
                if MaskFlags.per_dataset in flags and MaskFlags.alpha not in flags:
                    valid &= self.ds.read_masks(i, window=window) > 0
        else:
            valid = np.all(self.ds.read_masks(self.bands, window=window) > 0, axis=0)
            valid &= self.ds.dataset_mask(window=window) > 0
        valid &= np.isfinite(raw).all(axis=0)
        # An opaque alpha also validates all-black RGB. Use the black-border
        # heuristic only for images without coverage alpha.
        if self.exclude_black and not alpha:
            valid &= np.any(raw != 0, axis=0)
        if self.invalid_value is not None:
            valid &= np.any(raw != self.invalid_value, axis=0)
        x = normalize(raw, self.scale)
        x[:, ~valid] = 0
        return x, valid


def display_rgb(image: np.ndarray, valid: np.ndarray | None = None):
    """Preview-only stretch; NEVER used as model input."""
    if image.shape[0] < 3:
        rgb = np.repeat(image[:1], 3, axis=0)
    else:
        rgb = image[:3].copy()
    if valid is None:
        valid = np.any(rgb != 0, axis=0)
    for c in range(3):
        if valid.any():
            lo, hi = np.percentile(rgb[c][valid], [1, 99])
            rgb[c] = np.clip((rgb[c] - lo) / max(hi - lo, 1e-6), 0, 1)
    rgb[:, ~valid] = 0
    return np.moveaxis(rgb, 0, -1)
