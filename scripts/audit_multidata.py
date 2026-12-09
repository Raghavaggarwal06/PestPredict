"""Publish numerical dataset audit evidence without images, coordinates or host paths."""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
from PIL import Image

from pestpredict.multidata import cofly_holdout, fingerprint


def audit(prepared, cofly, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((Path(prepared) / "manifest.json").read_text())
    counts = Counter((r["source"], r["split"]) for r in manifest["scenes"])
    table = {
        source: {split: counts[source, split] for split in ("train", "val", "test")}
        for source in ("weedsgalore", "weedmap")
    }
    numerical = {
        "date": "2026-12-09",
        "prepared_manifest_sha256": fingerprint(Path(prepared) / "manifest.json"),
        "scene_counts": table,
        "training_tile_counts": dict(Counter(r["source"] for r in manifest["tiles"])),
        "weedmap_maps": dict(Counter(r["map_id"] for r in manifest["scenes"] if r["source"] == "weedmap")),
        "weedsgalore_split_sha256": manifest["weedsgalore_split_sha256"],
        "sources": {
            "weedsgalore": {
                "url": "https://github.com/GFZ/weedsgalore",
                "data_rights": "CC BY 4.0",
                "crop": "maize",
                "shape_hw": [600, 600],
                "rgb_dtype": "uint16",
                "gsd_m": 0.0025,
            },
            "weedmap": {
                "url": "https://doi.org/10.3929/ethz-c-000788571",
                "data_rights_record": "In Copyright - Non-Commercial Use Permitted",
                "included_license": "BSD 2-Clause text refers to software; data-rights scope unresolved",
                "decision": "Local noncommercial research; no combined-checkpoint redistribution or deployment",
                "crop": "sugar beet",
                "shape_hw": [360, 480],
                "rgb_dtype": "uint8",
                "downloaded": "RedEdge only; R/G/B/NIR/RE plus display composites",
                "not_used": "Sequoia lacks genuine blue and is not an RGB source",
                "mask_issues": [
                    "All green crop color annotations use index 10000, not documented crop index 1.",
                    "Actual masks use 0 valid / 255 invalid, inverted from archived README.",
                    "Strict documented color-label palette used; no vegetation heuristic.",
                ],
            },
            "cofly": {
                "url": "https://zenodo.org/records/6697343",
                "data_rights": "CC BY 4.0",
                "crop": "cotton",
                "shape_hw": [720, 1280],
                "rgb_dtype": "uint8",
                "gsd_m": None,
                "decision": "Entire 201-labeled-image field reserved for binary external evaluation only",
            },
            "supporting_paper": {
                "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC11719326/",
                "identity": "DRONEWEED maize/tomato classification crops, not CoFly",
                "decision": "Not pixel segmentation ground truth; not downloaded for training",
            },
        },
    }
    for source in ("weedmap", "cofly"):
        numerical["sources"][source]["acquisition"] = json.loads(
            Path(f"data/raw/{source}_acquisition.json").read_text()
        )
    mask_audit = Path("data/raw/multidata_sources/weedmap_mask_audit.json")
    if mask_audit.exists():
        numerical["weedmap_coverage_audit"] = json.loads(mask_audit.read_text())
    root = Path(cofly)
    records = cofly_holdout(root)
    pixels, dimensions = np.zeros(4, np.int64), Counter()
    for row in records:
        with Image.open(root / row["labels"]) as image:
            labels = np.asarray(image)
        if not np.isin(labels, [0, 1, 2, 3]).all():
            raise ValueError("Unexpected CoFly class IDs")
        pixels += np.bincount(labels.ravel(), minlength=4)
        with Image.open(root / row["image"]) as image:
            dimensions[str(image.size)] += 1
            if image.size != labels.shape[::-1] or image.mode != "RGB":
                raise ValueError("CoFly RGB/label alignment mismatch")
    numerical["sources"]["cofly"].update(
        raw_rgb_images=len(list((root / "images").glob("*.png"))),
        expert_masks=len(records),
        unmasked_images=165,
        label_ids=[0, 1, 2, 3],
        raw_class_pixels=pixels.tolist(),
        classes=["nonweed (cotton and soil)", "Johnson grass", "purslane", "field bindweed"],
        dimensions=dict(dimensions),
    )
    # Full filenames contain public field coordinates: keep them out of Git even
    # though this source is public. The reproducible IDs and hashes are sufficient.
    public_rows = [
        {
            key: row[key]
            for key in ["id", "source", "split", "group", "bands", "content_sha256", "labels_sha256", "task"]
        }
        for row in records
    ]
    (output / "cofly_holdout.json").write_text(json.dumps(public_rows, indent=2))
    (Path(prepared) / "cofly_holdout.local.json").write_text(json.dumps(records, indent=2))
    (output / "dataset_audit.json").write_text(json.dumps(numerical, indent=2))
    (output / "dataset_manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps({"source_scene_counts": table, "cofly_external_images": len(records)}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", default="data/processed/multidata-v3")
    parser.add_argument("--cofly", default="data/raw/cofly/CoFly-WeedDB")
    parser.add_argument("--output", default="research/multidata")
    args = parser.parse_args()
    audit(args.prepared, args.cofly, args.output)
