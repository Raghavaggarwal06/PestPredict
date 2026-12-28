"""Threshold adjustment reuses probabilities; never runs model fitting."""

import json
from pathlib import Path

import numpy as np
from PIL import Image
import rasterio
from rasterio.windows import Window
from rasterio.enums import Resampling

from .visualization import overlay
from .hosting import hosted_job


@hosted_job
def rethreshold(prediction_dir, threshold, output):
    if not 0 <= threshold <= 1:
        raise ValueError("Threshold must be in [0,1]")
    source, out = Path(prediction_dir), Path(output)
    out.mkdir(parents=True, exist_ok=True)
    metadata = json.loads((source / "prediction.json").read_text())
    rgb = np.asarray(Image.open(source / "original_preview.png")).astype(np.float32) / 255
    flagged = valid_count = 0
    if metadata["georeferenced"]:
        with rasterio.open(source / metadata["probability"]) as pr:
            profile = dict(pr.profile, dtype="uint8", nodata=255)
            mask_path = out / "weed_mask.tif"
            with rasterio.open(mask_path, "w", **profile) as dst:
                for row in range(0, pr.height, 512):
                    window = Window(0, row, pr.width, min(512, pr.height - row))
                    p = pr.read(1, window=window)
                    valid = (pr.read_masks(1, window=window) > 0) & np.isfinite(p)
                    mask = np.where(valid, (p >= threshold).astype("uint8"), 255).astype("uint8")
                    dst.write(mask, 1, window=window)
                    flagged += int(((mask == 1) & valid).sum())
                    valid_count += int(valid.sum())
            preview_p = pr.read(1, out_shape=rgb.shape[:2], resampling=Resampling.nearest)
            valid_preview = pr.read_masks(1, out_shape=rgb.shape[:2], resampling=Resampling.nearest) > 0
    else:
        p = np.load(source / metadata["probability"], mmap_mode="r")
        valid = np.isfinite(p)
        mask = np.where(valid, (p >= threshold).astype("uint8"), 255).astype("uint8")
        mask_path = out / "weed_mask.png"
        Image.fromarray(mask).save(mask_path)
        flagged, valid_count = int(((mask == 1) & valid).sum()), int(valid.sum())
        rr = np.minimum(
            ((np.arange(rgb.shape[0]) + 0.5) * p.shape[0] / rgb.shape[0]).astype(int), p.shape[0] - 1
        )
        cc = np.minimum(
            ((np.arange(rgb.shape[1]) + 0.5) * p.shape[1] / rgb.shape[1]).astype(int), p.shape[1] - 1
        )
        preview_p, valid_preview = p[np.ix_(rr, cc)], valid[np.ix_(rr, cc)]
    Image.fromarray(overlay(rgb, preview_p >= threshold, valid_preview)).save(out / "overlay.png")
    Image.fromarray((rgb * 255).astype("uint8")).save(out / "original_preview.png")
    metadata.update(
        threshold=threshold,
        mask=mask_path.name,
        probability=str((source / metadata["probability"]).resolve()),
        flagged_pixels=flagged,
        valid_pixels=valid_count,
        flagged_pixel_share=flagged / valid_count if valid_count else None,
    )
    (out / "prediction.json").write_text(json.dumps(metadata, indent=2))
    return metadata
