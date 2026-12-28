"""Stack a REAL labeled scene's RGB bands without inventing spatial metadata."""

import argparse
from pathlib import Path
import warnings
import numpy as np
from PIL import Image
import rasterio
from rasterio.enums import ColorInterp
from rasterio.errors import NotGeoreferencedWarning

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", default="data/raw/weedsgalore-dataset")
    p.add_argument("--scene", default="2023-06-06_0736")
    p.add_argument("--output", default="data/processed/demo_scene_rgb.tif")
    a = p.parse_args()
    root = Path(a.input) / a.scene[:10] / "images"
    arrays = []
    for band in ["R", "G", "B"]:
        with Image.open(root / f"{a.scene}_{band}.png") as im:
            arrays.append(np.asarray(im))
    image = np.stack(arrays)
    dest = Path(a.output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", NotGeoreferencedWarning)
        with rasterio.open(
            dest,
            "w",
            driver="GTiff",
            width=image.shape[2],
            height=image.shape[1],
            count=3,
            dtype=image.dtype,
            compress="deflate",
        ) as dst:
            dst.write(image)
            dst.colorinterp = (ColorInterp.red, ColorInterp.green, ColorInterp.blue)
            dst.update_tags(
                source_scene=a.scene, source="WeedsGalore; CC BY 4.0", spatial_status="pixel space only"
            )
    print(f"{dest}: original {image.dtype} RGB, NO geographic coordinates")
