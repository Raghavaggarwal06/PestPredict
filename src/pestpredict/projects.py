"""Small application service layer; CLI inference and GIS remain independent."""

from __future__ import annotations

import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image
import rasterio
from rasterio.enums import Resampling

from .inference import predict_raster
from .preprocessing import RasterInput
from .hosting import hosted_mode, hosted_job, HOSTED_UPLOAD_BYTES, HOSTED_MAX_PIXELS

MAX_UPLOAD_BYTES = 200 * 1024 * 1024
MAX_UI_PIXELS = 50_000_000


def validate_upload_name(name, size):
    if Path(name).suffix.lower() not in {".tif", ".tiff", ".png", ".jpg", ".jpeg"}:
        raise ValueError("Choose a TIFF, PNG, or JPEG image.")
    limit = HOSTED_UPLOAD_BYTES if hosted_mode() else MAX_UPLOAD_BYTES
    if not 0 < size <= limit:
        raise ValueError(
            f"Upload limit is {limit // (1024 * 1024)} MiB. Use the local CLI for larger rasters."
        )


def inspect_input(
    path, output, channels=3, bands=(1, 2, 3), scale=None, max_pixels=MAX_UI_PIXELS, available_bytes=None
):
    """Read headers only, then bound UI work and disk allocation before inference."""
    try:
        with RasterInput(path, tuple(bands), scale) as src:
            pixels = src.ds.width * src.ds.height
            if len(bands) != channels:
                raise ValueError("Selected bands must match the trained checkpoint input count.")
            limit = min(max_pixels, HOSTED_MAX_PIXELS) if hosted_mode() else max_pixels
            if pixels > limit:
                raise ValueError(
                    f"This image exceeds the interactive limit ({limit:,} pixels). Use scripts/predict.py locally for larger imagery."
                )
            if any(src.ds.dtypes[i - 1] not in ("uint8", "uint16") for i in bands) and scale is None:
                raise ValueError(
                    "Floating-point imagery needs a verified normalization divisor. Band scaling is not sensor calibration."
                )
            required = pixels * 12 + 50 * 1024 * 1024
            parent = Path(output)
            while not parent.exists():
                parent = parent.parent
            free = shutil.disk_usage(parent).free if available_bytes is None else available_bytes
            if free < required:
                raise ValueError("Insufficient disk space for probability rasters and overlap accumulators.")
            return {
                "width": src.ds.width,
                "height": src.ds.height,
                "georeferenced": src.georeferenced,
                "crs": src.ds.crs.to_string() if src.georeferenced else None,
                "pixels": pixels,
                "working_disk_estimate_bytes": required,
            }
    except rasterio.errors.RasterioIOError:
        raise ValueError(
            "The image could not be opened. Check that it is a supported, uncorrupted raster."
        ) from None


@hosted_job
def run_project(
    source,
    checkpoint,
    output,
    threshold=0.5,
    bands=(1, 2, 3),
    band_names=("R", "G", "B"),
    scale=None,
    device="auto",
    progress=None,
):
    if not Path(checkpoint).is_file():
        raise ValueError(
            "No trained checkpoint is available. Restore the bundled sample model or train one first."
        )
    if not np.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("Prediction threshold must be between 0 and 1.")
    inspect_input(source, output, len(bands), bands, scale)
    return predict_raster(
        source,
        checkpoint,
        output,
        bands=bands,
        band_names=band_names,
        scale=scale,
        threshold=threshold,
        device="cpu" if hosted_mode() else device,
        progress_callback=progress,
    )


def preview_probability(folder, shape=None):
    folder = Path(folder)
    meta = json.loads((folder / "prediction.json").read_text())
    if shape is None:
        with Image.open(folder / "original_preview.png") as image:
            shape = (image.height, image.width)
    path = folder / meta["probability"]
    if meta["georeferenced"]:
        with rasterio.open(path) as src:
            p = src.read(1, out_shape=shape, resampling=Resampling.nearest)
            valid = src.read_masks(1, out_shape=shape, resampling=Resampling.nearest) > 0
    else:
        original = np.load(path, mmap_mode="r")
        rr = np.minimum(
            ((np.arange(shape[0]) + 0.5) * original.shape[0] / shape[0]).astype(int), original.shape[0] - 1
        )
        cc = np.minimum(
            ((np.arange(shape[1]) + 0.5) * original.shape[1] / shape[1]).astype(int), original.shape[1] - 1
        )
        p = original[np.ix_(rr, cc)]
        valid = np.isfinite(p)
    return np.where(valid, p, np.nan)


def probability_rgb(probability):
    from matplotlib import colormaps

    valid = np.isfinite(probability)
    rgb = colormaps["viridis"](np.nan_to_num(probability, nan=0), bytes=True)[..., :3].copy()
    rgb[~valid] = 0
    return rgb
