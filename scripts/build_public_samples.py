"""Curate CC BY 4.0 GFZ scenes and original, explicitly synthetic GIS fixtures.

Never reads the private collection. All sources are checked against the public
dataset's known layout; this script is not a general farm-data publisher.
"""

from pathlib import Path
import json
import shutil
import hashlib

import numpy as np
from PIL import Image
import rasterio
from rasterio.enums import ColorInterp
from rasterio.transform import from_origin

from pestpredict.preprocessing import read_scene, display_rgb
from pestpredict.projects import run_project
from pestpredict.geospatial import export_zones

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "samples"


def main():
    source = ROOT / "data/raw/weedsgalore-dataset"
    checkpoint = ROOT / "results/unet_rgb/best.pt"
    DEST.mkdir(exist_ok=True)
    (DEST / "model").mkdir(exist_ok=True)
    shutil.copyfile(checkpoint, DEST / "model/unet_rgb.pt")
    shutil.copyfile(source / "LICENSE.txt", DEST / "LICENSE-CC-BY-4.0.txt")
    catalog = []
    # Fixed easy/mixed/difficult examples; all were already in the locked test.
    for scene, name in [
        ("2023-06-15_0735", "Dense late-season scene"),
        ("2023-06-06_0736", "Maize and mixed vegetation"),
        ("2023-05-25_0170", "Difficult early-season scene"),
    ]:
        folder = DEST / "weedsgalore" / scene
        folder.mkdir(parents=True, exist_ok=True)
        x, truth = read_scene(source, scene)
        raw = np.stack(
            [
                np.asarray(Image.open(source / scene[:10] / "images" / f"{scene}_{b}.png"))
                for b in ["R", "G", "B"]
            ]
        )
        with rasterio.open(
            folder / "rgb.tif",
            "w",
            driver="GTiff",
            width=600,
            height=600,
            count=3,
            dtype="uint16",
            compress="deflate",
        ) as out:
            out.write(raw)
            out.colorinterp = (ColorInterp.red, ColorInterp.green, ColorInterp.blue)
        Image.fromarray((display_rgb(x) * 255).astype("uint8")).save(folder / "display.png")
        Image.fromarray(truth).save(folder / "ground_truth.png")
        catalog.append(
            dict(
                id=scene,
                title=name,
                input=f"weedsgalore/{scene}/rgb.tif",
                thumbnail=f"weedsgalore/{scene}/display.png",
                truth=f"weedsgalore/{scene}/ground_truth.png",
                kind="Real labeled UAV scene",
                synthetic=False,
                georeferenced=False,
                license="CC BY 4.0",
                attribution="Celikkan et al., WeedsGalore, WACV 2025 / GFZ",
            )
        )
    folder = DEST / "synthetic"
    folder.mkdir(exist_ok=True)
    rng = np.random.default_rng(42)
    yy, xx = np.indices((512, 512))
    noise = rng.normal(0, 5, (512, 512))
    rgb = np.stack([132 + noise, 104 + noise, 74 + noise], axis=-1).clip(0, 255).astype("uint8")
    truth = np.zeros((512, 512), np.uint8)
    for cx in range(65, 500, 95):
        for cy in range(35, 500, 55):
            mask = ((xx - cx) / 11) ** 2 + ((yy - cy) / 19) ** 2 < 1
            rgb[mask] = [42, 112, 48]
            truth[mask] = 1
    for cx, cy, rx, ry in [(130, 110, 22, 17), (275, 340, 35, 28), (420, 180, 27, 24), (90, 440, 24, 18)]:
        mask = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1
        rgb[mask] = [48, 138, 40]
        truth[mask] = 2
    # Arbitrary test coordinates; not a real farm, not attached to real imagery.
    transform = from_origin(500000, 4400000, 0.1, 0.1)
    with rasterio.open(
        folder / "field.tif",
        "w",
        driver="GTiff",
        width=512,
        height=512,
        count=3,
        dtype="uint8",
        crs="EPSG:32616",
        transform=transform,
        compress="deflate",
    ) as out:
        out.write(np.moveaxis(rgb, -1, 0))
        out.colorinterp = (ColorInterp.red, ColorInterp.green, ColorInterp.blue)
    Image.fromarray(rgb).save(folder / "display.png")
    Image.fromarray(truth).save(folder / "ground_truth.png")
    with rasterio.open(
        folder / "reference_mask.tif",
        "w",
        driver="GTiff",
        width=512,
        height=512,
        count=1,
        dtype="uint8",
        crs="EPSG:32616",
        transform=transform,
        nodata=255,
    ) as out:
        out.write((truth == 2).astype("uint8"), 1)
    export_zones(
        folder / "reference_mask.tif",
        folder / "reference_zones.geojson",
        prediction_metadata={
            "source": "Original synthetic reference geometry; not model predictions",
            "model_identifier": "synthetic-reference-not-model",
            "threshold": None,
            "source_kind": "synthetic_reference",
            "synthetic": True,
        },
    )
    reference_zones = json.loads((folder / "reference_zones.geojson").read_text())
    for feature in reference_zones["features"]:
        feature["properties"]["mask_source"] = "samples/synthetic/reference_mask.tif"
    (folder / "reference_zones.geojson").write_text(json.dumps(reference_zones))
    catalog.append(
        dict(
            id="synthetic-field",
            title="Synthetic GIS sandbox",
            input="synthetic/field.tif",
            thumbnail="synthetic/display.png",
            truth="synthetic/ground_truth.png",
            kind="Synthetic geometry demonstration",
            synthetic=True,
            georeferenced=True,
            license="Original fixture; repository licensing policy applies",
            attribution="Generated by PestPredict code; not a real field",
        )
    )
    (DEST / "catalog.json").write_text(json.dumps(catalog, indent=2))
    for item in catalog:
        out = DEST / "predictions" / item["id"]
        if not (out / "prediction.json").exists():
            meta = run_project(DEST / item["input"], DEST / "model/unet_rgb.pt", out, device="cpu")
            # Publish only portable public-source references, never host paths.
            meta.update(source=item["input"], checkpoint="model/unet_rgb.pt", synthetic=item["synthetic"])
            (out / "prediction.json").write_text(json.dumps(meta, indent=2))
            if meta["georeferenced"]:
                export_zones(
                    out / meta["mask"],
                    out / "candidate_zones.geojson",
                    min_area_m2=0.01,
                    prediction_metadata=meta,
                )
                zones = json.loads((out / "candidate_zones.geojson").read_text())
                for f in zones["features"]:
                    f["properties"]["mask_source"] = "samples/predictions/synthetic-field/weed_mask.tif"
                (out / "candidate_zones.geojson").write_text(json.dumps(zones))
        meta = json.loads((out / "prediction.json").read_text())
        meta.update(
            source="samples/" + item["input"],
            checkpoint="samples/model/unet_rgb.pt",
            synthetic=item["synthetic"],
        )
        (out / "prediction.json").write_text(json.dumps(meta, indent=2))
    manifest = {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(DEST.rglob("*"))
        if p.is_file() and p.name != "manifest.json"
    }
    (DEST / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(
        "Built four attributed public samples and actual frozen-model predictions. No private sources read."
    )


if __name__ == "__main__":
    main()
