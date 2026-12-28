"""Local-only saved-region demonstration and a separate blinded annotation kit."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
import time
import zipfile

import numpy as np
from PIL import Image
import rasterio
from rasterio.windows import Window
from rasterio.transform import Affine
from pyproj import Transformer
from shapely import make_valid
from shapely.geometry import shape
from shapely.ops import unary_union
import torch

from .geospatial import generate_zones, polygonize, project
from .inference import predict_array
from .models import load_checkpoint, select_device
from .preprocessing import RasterInput
from .regions import crop_region, sample_regions
from .visualization import overlay

THRESHOLD = 0.5
UNANNOTATED = 255
OUTSIDE = 254


def file_hash(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def source_identity(source):
    s = Path(source).stat()
    return {"size_bytes": s.st_size, "mtime_ns": s.st_mtime_ns, "inode": s.st_ino}


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def export_blind_annotations(root, region_ids):
    """No probabilities, model masks, selection scores, GPS or EXIF enter kit."""
    root = Path(root)
    kit = root / "annotations_blind"
    kit.mkdir(mode=0o700)
    entries = []
    for region_id in region_ids:
        folder = kit / region_id
        folder.mkdir()
        with (
            rasterio.open(root / "regions" / region_id / "rgb.tif") as src,
            RasterInput(root / "regions" / region_id / "rgb.tif") as inp,
        ):
            raw = src.read([1, 2, 3])
            _, valid = inp.read()
        # A new PNG contains pixel values only, without source EXIF or geotags.
        Image.fromarray(np.moveaxis(raw, 0, -1)).save(folder / "image.png")
        template = np.where(valid, UNANNOTATED, OUTSIDE).astype("uint8")
        Image.fromarray(template).save(folder / "annotation.png")
        Image.fromarray(valid.astype("uint8") * 255).save(folder / "valid.png")
        entries.append(
            {
                "region_id": region_id,
                "image": f"{region_id}/image.png",
                "annotation": f"{region_id}/annotation.png",
                "validity": f"{region_id}/valid.png",
                "width": valid.shape[1],
                "height": valid.shape[0],
                "status": "unannotated",
            }
        )
    schema = {
        "classes": {"0": "background/soil/residue", "1": "crop", "2": "weed", "3": "uncertain"},
        "reserved": {"254": "outside valid imagery; do not annotate", "255": "unannotated; not background"},
        "entries": entries,
        "privacy": "private; sharing/competition permissions not established",
    }
    write_json(kit / "annotation_manifest.json", schema)
    with (kit / "review.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["region_id", "annotator", "crop_confirmed", "review_status", "notes"])
        writer.writerows([[region_id, "", "", "", ""] for region_id in region_ids])
    (kit / "README.txt").write_text(
        "PRIVATE BLINDED ANNOTATION KIT\n"
        "Only this folder/ZIP should be given to an authorized agronomist. Do not show the prediction demo.\n"
        "Imagery and public-display permissions remain unconfirmed; do not upload to a cloud labeling service.\n"
        "Confirm the crop with the provider. Green vegetation is not automatically weed.\n"
        "Label original-resolution pixels in annotation.png using integer values:\n"
        "0=background/soil/residue, 1=crop, 2=weed, 3=uncertain.\n"
        "254=outside valid imagery (fixed); 255=not yet annotated. Templates contain NO labels.\n"
        "Use valid.png (255=valid, 0=outside) to respect coverage. Preserve dimensions and region identifiers.\n"
        "Do not resize, smooth, or save indexed labels as JPEG/RGB. Keep one-channel uint8 PNG.\n"
        "Use uncertain=3 for ambiguous, occluded, or unidentifiable areas. Do not guess species.\n"
        "Complete review.csv; record crop identity, reviewer and uncertainties. Have a second expert review a subset.\n"
        "Before evaluation: explicitly exclude 3/254/255; require completed reviewed labels on valid pixels.\n"
        "This is a spatial/appearance pilot from one source survey, not an independent sample of all farms.\n"
    )
    # Verify kit templates are genuinely empty, then package ONLY the blinded directory.
    for entry in entries:
        values = np.asarray(Image.open(kit / entry["annotation"]))
        if not np.isin(values, [OUTSIDE, UNANNOTATED]).all():
            raise ValueError("Nonblank annotation template")
    with zipfile.ZipFile(root / "annotations_blind.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(kit.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(kit))
    return len(entries)


def prepare_selection(source, root, seed=20261201):
    source, root = Path(source).resolve(), Path(root).resolve()
    if root.exists() and any(root.iterdir()):
        raise FileExistsError(
            "Use a fresh private directory; selection/annotation files are never overwritten"
        )
    root.mkdir(parents=True, mode=0o700, exist_ok=True)
    started = time.perf_counter()
    identity = source_identity(source)
    selection = sample_regions(source, seed=seed)
    if not 20 <= len(selection["regions"]) <= 30:
        raise ValueError(
            "Fewer than 20 valid spatial cells; review sampling plan without consulting predictions"
        )
    selection.update(
        source=str(source),
        source_identity=identity,
        selection_seconds=time.perf_counter() - started,
        permissions={
            "local_processing": "authorized by user",
            "public_display": "unconfirmed",
            "competition_display": "unconfirmed",
            "external_upload": "not authorized",
        },
    )
    # Commit the entire sampling plan before any model weights/outputs are consulted.
    write_json(root / "selection.json", selection)
    for r in selection["regions"]:
        dest = root / "regions" / r["region_id"] / "rgb.tif"
        crop_region(source, dest, r["row"], r["col"], r["size"])
        with rasterio.open(dest) as src:
            raw = src.read([1, 2, 3])
        Image.fromarray(np.moveaxis(raw, 0, -1)).save(dest.parent / "original.png")
    export_blind_annotations(root, [r["region_id"] for r in selection["regions"]])
    if source_identity(source) != identity:
        raise RuntimeError("Source identity changed during selection/cropping")
    timing = {
        "selection_seconds": selection["selection_seconds"],
        "selection_crop_annotation_seconds": time.perf_counter() - started,
    }
    write_json(root / "preparation.json", timing)
    return selection


def _write_raster(path, array, reference, dtype, nodata):
    profile = dict(
        driver="GTiff",
        width=reference.width,
        height=reference.height,
        count=1,
        dtype=dtype,
        crs=reference.crs,
        transform=reference.transform,
        nodata=nodata,
        compress="deflate",
        tiled=True,
    )
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(array.astype(dtype), 1)


def verify_saved_region(source, crop, entry, prediction_dir=None):
    """Check all cropped pixels and exact window placement, without full-field reads."""
    with (
        rasterio.Env(GDAL_PAM_ENABLED="NO"),
        rasterio.open(source) as original,
        rasterio.open(crop) as region,
    ):
        window = Window(entry["col"], entry["row"], entry["size"], entry["size"])
        if region.crs != original.crs or region.transform != original.window_transform(window):
            raise ValueError("Crop CRS/affine differs from original window placement")
        if not np.array_equal(original.read([1, 2, 3], window=window), region.read([1, 2, 3])):
            raise ValueError("Cropped RGB differs from original pixels")
        for x, y in [(0, 0), (0.5, 0.5), (entry["size"], entry["size"])]:
            a = region.transform @ (x, y)
            b = original.transform @ (x + entry["col"], y + entry["row"])
            if not np.allclose(a, b, rtol=0, atol=1e-10):
                raise ValueError("Crop pixel-to-ground mismatch")
        if prediction_dir is not None:
            folder = Path(prediction_dir)
            with (
                RasterInput(crop) as inp,
                rasterio.open(folder / "weed_probability.tif") as pr,
                rasterio.open(folder / "weed_mask.tif") as mask,
            ):
                _, valid = inp.read()
                if not (
                    pr.crs == mask.crs == region.crs and pr.transform == mask.transform == region.transform
                ):
                    raise ValueError("Prediction spatial metadata mismatch")
                p, m = pr.read(1), mask.read(1)
                if not np.array_equal(m != 255, valid) or not np.array_equal(pr.read_masks(1) > 0, valid):
                    raise ValueError("Prediction validity mismatch")
                if not (np.isfinite(p[valid]).all() and np.all((p[valid] >= 0) & (p[valid] <= 1))):
                    raise ValueError("Invalid model probabilities")
                if not np.array_equal(m[valid] == 1, p[valid] >= THRESHOLD):
                    raise ValueError("Frozen threshold mismatch")
                zones = json.loads((folder / "candidate_zones.geojson").read_text())
                to_source = Transformer.from_crs(4326, region.crs, always_xy=True).transform
                inverse = ~region.transform

                def to_pixels(lon, lat):
                    x, y = to_source(lon, lat)
                    return (
                        inverse.a * x + inverse.b * y + inverse.c,
                        inverse.d * x + inverse.e * y + inverse.f,
                    )

                actual = unary_union(
                    [make_valid(project(to_pixels, shape(f["geometry"]))) for f in zones["features"]]
                )
                expected = make_valid(polygonize((m == 1).astype("uint8"), Affine.identity(), valid))
                # Round-trip boundaries must agree within 0.001 pixel; a crop
                # offset/CRS or longitude/latitude swap fails by a large margin.
                if actual.symmetric_difference(expected).area > 0.001 * expected.length + 1e-4:
                    raise ValueError("Geographic polygons do not round-trip to the predicted source pixels")
    return True


def run_predictions(root, checkpoint, device="auto"):
    root, checkpoint = Path(root).resolve(), Path(checkpoint).resolve()
    if (root / "demo.json").exists() or (root / "predictions").exists():
        raise FileExistsError("Predictions exist; use saved outputs or a fresh private run directory")
    selection = json.loads((root / "selection.json").read_text())
    source = selection["source"]
    if source_identity(source) != selection["source_identity"]:
        raise RuntimeError("Source identity differs from frozen selection")
    frozen_selection_hash, checkpoint_hash = file_hash(root / "selection.json"), file_hash(checkpoint)
    blind_hash = file_hash(root / "annotations_blind.zip")
    started = time.perf_counter()
    torch.set_num_threads(4)
    dev = select_device(device)
    model, ckpt = load_checkpoint(checkpoint, dev)
    cfg = ckpt["config"]
    if cfg["bands"] != ["R", "G", "B"] or cfg["in_channels"] != 3 or cfg["weed_class"] != 2:
        raise ValueError("Use the existing trained RGB/weed-class-2 checkpoint")
    model.eval().requires_grad_(False)
    records = []
    for entry in selection["regions"]:
        tick = time.perf_counter()
        rid = entry["region_id"]
        crop = root / "regions" / rid / "rgb.tif"
        folder = root / "predictions" / rid
        folder.mkdir(parents=True)
        with RasterInput(crop) as src:
            image, valid = src.read()
            p = predict_array(model, image, valid, dev, cfg["patch_size"], cfg["overlap"])
            probability = np.where(valid, p, -9999).astype("float32")
            mask = np.where(valid, p >= THRESHOLD, 255).astype("uint8")
            _write_raster(folder / "weed_probability.tif", probability, src.ds, "float32", -9999.0)
            _write_raster(folder / "weed_mask.tif", mask, src.ds, "uint8", 255)
            rgb = src.ds.read([1, 2, 3])
            rgb = np.moveaxis(rgb, 0, -1)
            Image.fromarray(overlay(rgb.astype("float32") / 255, p >= THRESHOLD, valid)).save(
                folder / "overlay.png"
            )
            shade = np.round(np.clip(np.nan_to_num(p, nan=0), 0, 1) * 255).astype("uint8")
            Image.fromarray(np.dstack([shade, shade, shade, valid.astype("uint8") * 255])).save(
                folder / "probability.png"
            )
            Image.fromarray(mask).save(folder / "weed_mask.png")
            zones, summary = generate_zones(
                mask,
                valid,
                src.ds.transform,
                src.ds.crs,
                properties={
                    "source": "private Dhyan RGB region",
                    "region_id": rid,
                    "model_identifier": checkpoint_hash,
                    "threshold": THRESHOLD,
                },
            )
            write_json(folder / "candidate_zones.geojson", zones)
            write_json(folder / "candidate_zones.summary.json", summary)
        verify_saved_region(source, crop, entry, folder)
        record = {
            "region_id": rid,
            "valid_pixels": int(valid.sum()),
            "flagged_pixels": int(((mask == 1) & valid).sum()),
            "predicted_pixel_share": float(((mask == 1) & valid).sum() / valid.sum()),
            "candidate_area_m2": summary["candidate_area_m2"],
            "candidate_share": summary["candidate_share"],
            "zone_count": summary["zone_count"],
            "seconds": time.perf_counter() - tick,
            "original": f"regions/{rid}/original.png",
            "crop": f"regions/{rid}/rgb.tif",
            "overlay": f"predictions/{rid}/overlay.png",
            "probability_preview": f"predictions/{rid}/probability.png",
            "probability": f"predictions/{rid}/weed_probability.tif",
            "mask": f"predictions/{rid}/weed_mask.tif",
            "zones": f"predictions/{rid}/candidate_zones.geojson",
        }
        records.append(record)
        print(f"{rid}: saved unverified predictions; {record['seconds']:.2f}s", flush=True)
    if (
        file_hash(checkpoint) != checkpoint_hash
        or file_hash(root / "selection.json") != frozen_selection_hash
    ):
        raise RuntimeError("Frozen checkpoint or selection changed")
    if (
        file_hash(root / "annotations_blind.zip") != blind_hash
        or source_identity(source) != selection["source_identity"]
    ):
        raise RuntimeError("Blinded kit or original source changed")
    preparation = json.loads((root / "preparation.json").read_text())
    result = {
        "version": 1,
        "title": "Dhyan Field Demo",
        "threshold": THRESHOLD,
        "region_size": selection["region_size"],
        "region_count": len(records),
        "device": str(dev),
        "checkpoint_sha256": checkpoint_hash,
        "selection_sha256": frozen_selection_hash,
        "annotation_zip_sha256": blind_hash,
        "seed": selection["seed"],
        "strategy": selection["strategy"],
        "candidate_windows_examined": selection["candidate_windows_examined"],
        "min_component_area_m2": 0.0,
        "buffer_m": 0.0,
        "preparation_seconds": preparation["selection_crop_annotation_seconds"],
        "prediction_export_verification_seconds": time.perf_counter() - started,
        "regions": records,
        "permissions": selection["permissions"],
        "status": "PRIVATE — unverified model predictions; no expert ground truth; no accuracy established",
        "verification": {
            "all_region_pixels_checked": True,
            "crop_transform_preserved": True,
            "geojson_round_trips_to_prediction_pixels": True,
            "checkpoint_unchanged": True,
            "selection_frozen_before_inference": True,
            "blinded_annotation_zip_unchanged": True,
            "source_stat_identity_unchanged": True,
        },
    }
    write_json(root / "demo.json", result)
    return result
