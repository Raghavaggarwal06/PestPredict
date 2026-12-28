"""CPU smoke demo using only committed public assets; no private data or download."""

import json
from pathlib import Path
import tempfile

import rasterio

from pestpredict.projects import run_project
from pestpredict.geospatial import export_zones


def main():
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="pestpredict-smoke-") as temp:
        output = Path(temp) / "prediction"
        result = run_project(
            root / "samples/weedsgalore/2023-06-06_0736/rgb.tif",
            root / "samples/model/unet_rgb.pt",
            output,
            device="cpu",
        )
        assert result["valid_pixels"] == 360000 and not result["georeferenced"]
        assert result["flagged_pixels"] > 0
        assert (output / "overlay.png").is_file() and not list(output.glob("*.geojson"))
        collection, summary = export_zones(
            root / "samples/synthetic/reference_mask.tif",
            Path(temp) / "reference.geojson",
            prediction_metadata={"source_kind": "synthetic_reference", "threshold": None},
        )
        assert len(collection["features"]) == 4 and summary["candidate_area_m2"] > 0
        for f in collection["features"]:
            assert f["geometry"]["type"] in ("Polygon", "MultiPolygon")
        with rasterio.open(root / "samples/synthetic/field.tif") as src:
            assert src.crs.to_epsg() == 32616
        print(
            json.dumps(
                {"cpu_real_inference": "passed", "synthetic_gis_export": "passed", "private_data_used": False}
            )
        )


if __name__ == "__main__":
    main()
