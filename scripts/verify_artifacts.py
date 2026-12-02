"""Verify actual saved field raster alignment/threshold/nodata in bounded windows."""

import argparse
import json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.windows import Window
from pestpredict.preprocessing import RasterInput

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prediction", required=True)
    a = p.parse_args()
    out = Path(a.prediction)
    meta = json.loads((out / "prediction.json").read_text())
    if not meta["georeferenced"]:
        raise ValueError("This check requires geographic field outputs")
    valid_count = flagged_count = 0
    with (
        RasterInput(
            meta["source"],
            tuple(meta["raster_band_indexes"]),
            exclude_black=meta["exclude_black"],
            invalid_value=meta.get("invalid_value"),
        ) as source,
        rasterio.open(out / meta["probability"]) as probability,
        rasterio.open(out / meta["mask"]) as mask,
    ):
        assert source.ds.crs == probability.crs == mask.crs
        assert source.ds.transform == probability.transform == mask.transform
        assert source.ds.shape == probability.shape == mask.shape
        for row in range(0, mask.height, 256):
            window = Window(0, row, mask.width, min(256, mask.height - row))
            _, valid = source.read(window)
            m, pr = mask.read(1, window=window), probability.read(1, window=window)
            assert np.array_equal(m != 255, valid), "Source/output nodata disagreement"
            assert np.array_equal(probability.read_masks(1, window=window) > 0, valid)
            assert np.isfinite(pr[valid]).all()
            assert (pr[valid] >= 0).all() and (pr[valid] <= 1).all()
            assert np.array_equal(m[valid] == 1, pr[valid] >= meta["threshold"])
            valid_count += int(valid.sum())
            flagged_count += int((m == 1).sum())
    assert valid_count == meta["valid_pixels"] and flagged_count == meta["flagged_pixels"]
    result = {
        "spatial_metadata_preserved": True,
        "all_pixels_checked": True,
        "nodata_matches_source": True,
        "mask_matches_probability_threshold": True,
        "valid_pixels": valid_count,
        "flagged_pixels": flagged_count,
    }
    (out / "verification.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
