"""CPU inference and geographic export smoke for a local research checkpoint."""

import argparse
import json
from pathlib import Path
import platform
import resource
import tempfile
import time

import numpy as np
import rasterio
from shapely.geometry import shape

from pestpredict.geospatial import export_zones
from pestpredict.inference import predict_raster
from pestpredict.multidata import fingerprint


def check(checkpoint, output):
    checkpoint = Path(checkpoint)
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="pestpredict-candidate-") as temporary:
        root = Path(temporary)
        source = Path("samples/synthetic/field.tif")
        metadata = predict_raster(source, checkpoint, root / "prediction", device="cpu")
        with (
            rasterio.open(source) as raw,
            rasterio.open(root / "prediction" / metadata["probability"]) as p,
            rasterio.open(root / "prediction" / metadata["mask"]) as m,
        ):
            assert raw.crs == p.crs == m.crs
            assert raw.transform == p.transform == m.transform
            assert raw.shape == p.shape == m.shape
            mask, probabilities = m.read(1), p.read(1)
            valid = mask != 255
            assert np.isfinite(probabilities[valid]).all()
            assert np.array_equal(mask[valid], probabilities[valid] >= 0.5)
        collection, summary = export_zones(
            root / "prediction" / metadata["mask"], root / "zones.geojson", prediction_metadata=metadata
        )
        for feature in collection["features"]:
            geometry = shape(feature["geometry"])
            assert geometry.is_valid and not geometry.is_empty
            assert feature["properties"]["operator_approved"] is False
        assert (root / "prediction" / "overlay.png").is_file()
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        peak_mib = peak / (1024**2 if platform.system() == "Darwin" else 1024)
        report = {
            "checkpoint_sha256": fingerprint(checkpoint),
            "cpu_inference": "passed",
            "probability_mask_threshold_agreement": "passed",
            "crs_affine_preserved": "passed",
            "geographic_export": "passed",
            "candidate_polygons": summary["zone_count"],
            "overlay": "passed",
            "seconds": time.monotonic() - start,
            "process_peak_mib": peak_mib,
            "resource_limit": "Local process measurement, not a Render Linux memory or concurrency guarantee",
            "synthetic_fixture": True,
            "private_data_used": False,
        }
    Path(output).write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    check(args.checkpoint, args.output)
