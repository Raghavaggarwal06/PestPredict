"""Prediction-independent bounded sampling and exact georeferenced cropping.

This module does not import a model or inspect model outputs.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import ColorInterp
from rasterio.windows import Window

from .preprocessing import RasterInput


def appearance_features(image, valid):
    """Green appearance and background brightness proxies, never weed labels."""
    r, g, b = image[:3]
    green = (2 * g - r - b) / np.maximum(r + g + b, 1e-6) > 0.1
    non_green = valid & ~green
    brightness = np.mean(image[:3], axis=0)
    return {
        "green_appearance_share": float(green[valid].mean()),
        "background_brightness": float(np.median(brightness[non_green if non_green.any() else valid])),
        "valid_fraction": float(valid.mean()),
    }


def sample_regions(
    source,
    size=512,
    grid=(5, 5),
    seed=20261201,
    candidates_per_cell=6,
    max_attempts_per_cell=18,
    min_valid=0.95,
):
    """One nonoverlapping window per spatial cell, using only RGB appearance.

    Quantile targets for green appearance and background brightness cycle by
    cell; no trained output participates in screening or selection.
    """
    if size < 16 or min(grid) < 1 or not 0 < min_valid <= 1:
        raise ValueError("Invalid region/grid/coverage configuration")
    if not 1 <= candidates_per_cell <= max_attempts_per_cell:
        raise ValueError("Invalid bounded candidate budget")
    rng = np.random.default_rng(seed)
    regions, skipped, candidate_log = [], [], []
    with rasterio.Env(GDAL_PAM_ENABLED="NO", GDAL_CACHEMAX=32 * 1024 * 1024), RasterInput(source) as src:
        if not src.georeferenced:
            raise ValueError("Sampling requires real embedded CRS and affine")
        if any(t != "uint8" for t in src.ds.dtypes[:3]) or tuple(src.ds.colorinterp[:3]) != (
            ColorInterp.red,
            ColorInterp.green,
            ColorInterp.blue,
        ):
            raise ValueError("This demo expects verified uint8 RGB in bands 1,2,3")
        row_edges = np.linspace(0, src.ds.height, grid[0] + 1, dtype=int)
        col_edges = np.linspace(0, src.ds.width, grid[1] + 1, dtype=int)
        if min(np.diff(row_edges)) < size or min(np.diff(col_edges)) < size:
            raise ValueError("Spatial cells must each fit the requested region")
        for ir in range(grid[0]):
            for ic in range(grid[1]):
                cell = ir * grid[1] + ic
                candidates, tried = [], set()
                # Seeded candidates have no overlap across distinct spatial cells.
                for attempt in range(max_attempts_per_cell):
                    row = int(rng.integers(row_edges[ir], row_edges[ir + 1] - size + 1))
                    col = int(rng.integers(col_edges[ic], col_edges[ic + 1] - size + 1))
                    if (row, col) in tried:
                        continue
                    tried.add((row, col))
                    image, valid = src.read(Window(col, row, size, size))
                    entry = {
                        "cell_row": ir,
                        "cell_col": ic,
                        "row": row,
                        "col": col,
                        "size": size,
                        "attempt": attempt,
                        "valid_fraction": float(valid.mean()),
                    }
                    if valid.mean() >= min_valid:
                        entry.update(appearance_features(image, valid))
                        candidates.append(entry)
                    candidate_log.append(entry.copy())
                    if len(candidates) >= candidates_per_cell:
                        break
                if not candidates:
                    skipped.append(
                        {"cell_row": ir, "cell_col": ic, "reason": "no candidate meets valid coverage"}
                    )
                    continue
                n = len(candidates)
                # Stable ranks make tie handling reproducible without prediction feedback.
                ranks = []
                for key in ("green_appearance_share", "background_brightness"):
                    order = np.argsort([c[key] for c in candidates], kind="stable")
                    rank = np.empty(n, float)
                    rank[order] = np.linspace(0, 1, n) if n > 1 else 0.5
                    ranks.append(rank)
                green_target = [0.1, 0.5, 0.9][cell % 3]
                brightness_target = [0.1, 0.5, 0.9][(ir + 2 * ic) % 3]
                cost = np.abs(ranks[0] - green_target) + 0.35 * np.abs(ranks[1] - brightness_target)
                chosen = dict(candidates[int(np.argmin(cost))])
                chosen.update(
                    region_id=f"DHYAN-R{len(regions) + 1:02d}",
                    green_quantile_target=green_target,
                    brightness_quantile_target=brightness_target,
                    eligible_candidates=n,
                )
                regions.append(chosen)
        identity = {
            "width": src.ds.width,
            "height": src.ds.height,
            "crs": src.ds.crs.to_string(),
            "transform": list(src.ds.transform)[:6],
            "dtype": "uint8",
        }
    return {
        "version": 1,
        "seed": seed,
        "region_size": size,
        "grid": list(grid),
        "candidates_per_cell": candidates_per_cell,
        "max_attempts_per_cell": max_attempts_per_cell,
        "min_valid": min_valid,
        "source_grid": identity,
        "regions": regions,
        "skipped_cells": skipped,
        "candidate_windows_examined": len(candidate_log),
        "candidate_log": candidate_log,
        "strategy": "seeded spatial cells; cycling RGB green-appearance and non-green brightness quantiles; no model outputs",
        "interpretation": "appearance-stratified pilot, not random-field prevalence estimation; green is not weed",
    }


def crop_region(source, destination, row, col, size=512):
    """Preserve exact source pixels and window affine; remove colliding nodata."""
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(destination)
    with rasterio.Env(GDAL_PAM_ENABLED="NO", GDAL_TIFF_INTERNAL_MASK=True), RasterInput(source) as src:
        if not src.georeferenced:
            raise ValueError("No geographic cropping without real CRS and affine")
        if not all(isinstance(v, int) for v in (row, col, size)) or min(row, col) < 0 or size < 1:
            raise ValueError("Crop offsets/size must be in-bounds integers")
        if row + size > src.ds.height or col + size > src.ds.width:
            raise ValueError("Crop exceeds source bounds")
        window = Window(col, row, size, size)
        _, valid = src.read(window)
        # Copy RGB and existing alpha only, never per-source GPS/EXIF/private tags.
        alpha = [i for i, c in enumerate(src.ds.colorinterp, 1) if c == ColorInterp.alpha]
        indexes = [1, 2, 3] + alpha[:1]
        raw = src.ds.read(indexes, window=window)
        transform = src.ds.window_transform(window)
        profile = dict(
            driver="GTiff",
            width=size,
            height=size,
            count=len(indexes),
            dtype=raw.dtype,
            crs=src.ds.crs,
            transform=transform,
            nodata=None,
            compress="deflate",
            tiled=True,
        )
        destination.parent.mkdir(parents=True, exist_ok=True)
        with rasterio.open(destination, "w", **profile) as dst:
            dst.write(raw)
            dst.colorinterp = tuple(src.ds.colorinterp[i - 1] for i in indexes)
            dst.write_mask(valid.astype("uint8") * 255)
        return {
            "window": {"row": row, "col": col, "size": size},
            "crs": src.ds.crs.to_string(),
            "transform": list(transform)[:6],
            "valid_pixels": int(valid.sum()),
        }
