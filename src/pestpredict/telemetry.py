"""Opt-in local scalar-only benchmark records; never sends data to analytics."""

from datetime import datetime, timezone
from functools import wraps
import inspect
import json
import math
import os
from pathlib import Path
import resource
import sys
import time
import uuid
import warnings

from .hosting import hosted_mode


def valid_imagery_acres(mask_path):
    import numpy as np
    from pyproj import Transformer
    import rasterio
    from .geospatial import local_metric_crs, polygonize, project
    from .finance.common import ACRE_M2

    with rasterio.open(mask_path) as ds:
        # Bounded optional area measurement; no partial-footprint extrapolation.
        if not ds.crs or ds.width * ds.height > 1_000_000:
            return None
        valid = ds.read_masks(1) > 0
        if not valid.any():
            return 0.0
        footprint = polygonize(valid.astype(np.uint8), ds.transform, valid)
        metric = local_metric_crs(footprint, ds.crs)
        return (
            project(Transformer.from_crs(ds.crs, metric, always_xy=True).transform, footprint).area / ACRE_M2
        )


def measured_inference(function):
    @wraps(function)
    def run(*args, **kwargs):
        directory = os.environ.get("PESTPREDICT_TELEMETRY_DIR")
        if not directory or hosted_mode():
            return function(*args, **kwargs)
        bound = inspect.signature(function).bind(*args, **kwargs)
        result = None
        record = {
            "schema_version": 1,
            "job_id": uuid.uuid4().hex,
            "width": None,
            "height": None,
            "valid_mapped_acres": None,
            "resource_type": "unknown",
            "success": False,
        }
        try:
            import rasterio

            with rasterio.open(bound.arguments["input_path"]) as src:
                record.update(width=src.width, height=src.height)
        except Exception:
            pass  # Measurement must not change inference exception behavior.
        started = time.perf_counter()
        try:
            result = function(*args, **kwargs)
            record["success"] = True
            record["resource_type"] = str(result.get("device", "unknown"))
            return result
        finally:
            record["duration_seconds"] = time.perf_counter() - started
            record["finished_utc"] = datetime.now(timezone.utc).isoformat()
            record["peak_process_rss_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
                1 if sys.platform == "darwin" else 1024
            )
            try:
                price = float(os.environ["PESTPREDICT_COMPUTE_USD_PER_HOUR"])
                price = price if math.isfinite(price) and price >= 0 else None
            except (KeyError, ValueError):
                price = None
            record["compute_usd_per_hour"] = price
            record["estimated_compute_cost"] = (
                price * record["duration_seconds"] / 3600 if price is not None else None
            )
            try:
                if result and result.get("georeferenced"):
                    record["valid_mapped_acres"] = valid_imagery_acres(
                        Path(bound.arguments["output"]) / result["mask"]
                    )
            except Exception:
                pass
            record["area_status"] = (
                "valid imagery support; not verified field boundary"
                if record["valid_mapped_acres"] is not None
                else "unknown: failure, pixel-space input or bounded measurement limit"
            )
            try:
                folder = Path(directory)
                folder.mkdir(parents=True, exist_ok=True, mode=0o700)
                target = folder / f"{record['job_id']}.json"
                target.write_text(json.dumps(record, allow_nan=False), encoding="utf-8")
                target.chmod(0o600)
            except OSError:
                warnings.warn("Local cost telemetry could not be saved", RuntimeWarning)

    return run
