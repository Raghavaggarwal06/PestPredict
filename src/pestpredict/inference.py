"""Windowed inference with disk-backed overlap blending and explicit nodata."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image
import rasterio
from rasterio.enums import Resampling, ColorInterp
from rasterio.windows import Window
import torch

from .models import load_checkpoint, select_device
from .preprocessing import RasterInput, display_rgb, starts
from .visualization import overlay
from .hosting import hosted_mode
from .telemetry import measured_inference


def blend_weights(size):
    line = np.maximum(np.hanning(size), 0.05).astype(np.float32)
    return line[:, None] * line[None, :]


@torch.inference_mode()
def predict_array(model, image, valid, device, size=256, overlap=64):
    """Shared exact-size scene inference, also used during evaluation."""
    if image.shape[1:] != valid.shape:
        raise ValueError("Input/validity alignment mismatch")
    h, w = valid.shape
    sums, counts = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    weights = blend_weights(size)
    model.eval()
    for r in starts(h, size, overlap):
        for c in starts(w, size, overlap):
            rh, cw = min(size, h - r), min(size, w - c)
            vv = valid[r : r + rh, c : c + cw]
            if not vv.any():
                continue
            tile = np.zeros((image.shape[0], size, size), np.float32)
            tile[:, :rh, :cw] = image[:, r : r + rh, c : c + cw]
            p = model(torch.from_numpy(tile[None]).to(device)).softmax(1)[0, 2].cpu().numpy()[:rh, :cw]
            weight = weights[:rh, :cw] * vv
            sums[r : r + rh, c : c + cw] += p * weight
            counts[r : r + rh, c : c + cw] += weight
    result = np.full((h, w), np.nan, np.float32)
    np.divide(sums, counts, out=result, where=counts > 0)
    return result


def validate_bands(source, cfg, band_names):
    if len(source.bands) != cfg["in_channels"]:
        raise ValueError("Number of selected raster bands does not match checkpoint")
    if band_names is None:
        inferred = {ColorInterp.red: "R", ColorInterp.green: "G", ColorInterp.blue: "B"}
        band_names = [inferred.get(source.ds.colorinterp[i - 1]) for i in source.bands]
    if list(band_names) != cfg["bands"]:
        raise ValueError(
            f"Explicit --band-names in checkpoint order {cfg['bands']} required; verify input metadata"
        )


@measured_inference
def predict_raster(
    input_path,
    checkpoint,
    output,
    bands=(1, 2, 3),
    band_names=None,
    scale=None,
    threshold=None,
    patch_size=None,
    overlap=None,
    device="auto",
    exclude_black=None,
    invalid_value=None,
    progress_callback=None,
):
    torch.set_num_threads(1 if hosted_mode() else 4)
    device = select_device(device)
    model, ckpt = load_checkpoint(checkpoint, device)
    cfg = ckpt["config"]
    threshold = cfg["threshold"] if threshold is None else threshold
    if not 0 <= threshold <= 1:
        raise ValueError("Threshold must be in [0,1]")
    size = patch_size or cfg["patch_size"]
    overlap = cfg["overlap"] if overlap is None else overlap
    starts(1, size, overlap)  # Validate before output allocation.
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    if (out / "prediction.json").exists():
        raise FileExistsError("Prediction exists; choose a new output directory")
    black = cfg.get("exclude_black", True) if exclude_black is None else exclude_black
    with RasterInput(input_path, tuple(bands), scale, black, invalid_value) as src:
        validate_bands(src, cfg, band_names)
        h, w = src.ds.height, src.ds.width
        rows, cols = starts(h, size, overlap), starts(w, size, overlap)
        weights = blend_weights(size)
        # Two float arrays on disk rather than whole-field tensors on the GPU/RAM.
        with tempfile.TemporaryDirectory(prefix="pestpredict-", dir=out) as temp:
            total = np.memmap(Path(temp) / "sum.f32", dtype="float32", mode="w+", shape=(h, w))
            count = np.memmap(Path(temp) / "count.f32", dtype="float32", mode="w+", shape=(h, w))
            total[:] = 0
            count[:] = 0
            tiles = 0
            for row in rows:
                for col in cols:
                    rh, cw = min(size, h - row), min(size, w - col)
                    x, valid = src.read(Window(col, row, cw, rh))
                    if valid.any():
                        tile = np.zeros((len(bands), size, size), np.float32)
                        tile[:, :rh, :cw] = x
                        with torch.inference_mode():
                            p = (
                                model(torch.from_numpy(tile[None]).to(device))
                                .softmax(1)[0, 2]
                                .cpu()
                                .numpy()[:rh, :cw]
                            )
                        weight = weights[:rh, :cw] * valid
                        total[row : row + rh, col : col + cw] += p * weight
                        count[row : row + rh, col : col + cw] += weight
                    tiles += 1
                print(f"Inference row {row}/{h}; {tiles}/{len(rows) * len(cols)} windows", flush=True)
                if progress_callback:
                    progress_callback(tiles, len(rows) * len(cols), "Analyzing valid image windows")
            geo = src.georeferenced
            probability_path = out / ("weed_probability.tif" if geo else "weed_probability.npy")
            mask_path = out / ("weed_mask.tif" if geo else "weed_mask.png")
            profile = dict(
                driver="GTiff",
                width=w,
                height=h,
                count=1,
                compress="deflate",
                tiled=True,
                BIGTIFF="IF_SAFER",
                crs=src.ds.crs,
                transform=src.ds.transform,
            )
            valid_pixels, flagged_pixels = 0, 0
            if geo:
                prob_writer = rasterio.open(probability_path, "w", dtype="float32", nodata=-9999.0, **profile)
                mask_writer = rasterio.open(mask_path, "w", dtype="uint8", nodata=255, **profile)
            else:
                prob_array = np.lib.format.open_memmap(
                    probability_path, mode="w+", dtype="float32", shape=(h, w)
                )
                mask_array = np.memmap(Path(temp) / "mask.u8", mode="w+", dtype="uint8", shape=(h, w))
            try:
                for row in range(0, h, 512):
                    rh = min(512, h - row)
                    cnt = np.asarray(count[row : row + rh])
                    valid = cnt > 0
                    p = np.full((rh, w), -9999.0 if geo else np.nan, np.float32)
                    np.divide(total[row : row + rh], cnt, out=p, where=valid)
                    mask = np.where(valid, (p >= threshold).astype(np.uint8), 255).astype(np.uint8)
                    valid_pixels += int(valid.sum())
                    flagged_pixels += int(((mask == 1) & valid).sum())
                    if geo:
                        window = Window(0, row, w, rh)
                        prob_writer.write(p, 1, window=window)
                        mask_writer.write(mask, 1, window=window)
                    else:
                        prob_array[row : row + rh] = p
                        mask_array[row : row + rh] = mask
                if not geo:
                    prob_array.flush()
                    Image.fromarray(mask_array).save(mask_path)
                    del prob_array, mask_array
            finally:
                if geo:
                    prob_writer.close()
                    mask_writer.close()
            # A bounded preview, using full raster inference values sampled at pixel centers.
            factor = min(1.0, 1600 / max(h, w))
            ph, pw = max(1, round(h * factor)), max(1, round(w * factor))
            preview_raw = src.ds.read(
                src.bands, out_shape=(len(bands), ph, pw), resampling=Resampling.nearest
            )
            from .preprocessing import normalize

            preview = normalize(preview_raw, scale)
            rr = np.minimum(((np.arange(ph) + 0.5) * h / ph).astype(int), h - 1)
            cc = np.minimum(((np.arange(pw) + 0.5) * w / pw).astype(int), w - 1)
            cnt = np.asarray(count[np.ix_(rr, cc)])
            sums = np.asarray(total[np.ix_(rr, cc)])
            valid = cnt > 0
            p = np.divide(sums, cnt, out=np.zeros_like(sums), where=valid)
            rgb = display_rgb(preview, valid)
            Image.fromarray((rgb * 255).astype("uint8")).save(out / "original_preview.png")
            Image.fromarray(overlay(rgb, p >= threshold, valid)).save(out / "overlay.png")
            del total, count
        checkpoint_hash = hashlib.file_digest(Path(checkpoint).open("rb"), "sha256").hexdigest()
        metadata = {
            "source": str(Path(input_path).resolve()),
            "model_identifier": checkpoint_hash,
            "model_version": cfg.get("experiment_version", f"unet-rgb-epoch{ckpt.get('epoch', 'unknown')}"),
            "model_training_sources": (ckpt.get("provenance") or {}).get("sources", []),
            "checkpoint": str(Path(checkpoint).resolve()),
            "threshold": threshold,
            "bands": cfg["bands"],
            "raster_band_indexes": list(bands),
            "scale": scale or "dtype_max",
            "exclude_black": black,
            "invalid_value": invalid_value,
            "patch_size": size,
            "overlap": overlap,
            "device": str(device),
            "georeferenced": geo,
            "crs": src.ds.crs.to_string() if geo else None,
            "transform": list(src.ds.transform)[:6] if geo else None,
            "height": h,
            "width": w,
            "valid_pixels": valid_pixels,
            "flagged_pixels": flagged_pixels,
            "flagged_pixel_share": flagged_pixels / valid_pixels if valid_pixels else None,
            "probability": probability_path.name,
            "mask": mask_path.name,
            "status": "candidate model predictions for operator review; not confirmed weeds",
        }
        (out / "prediction.json").write_text(json.dumps(metadata, indent=2))
        return metadata
