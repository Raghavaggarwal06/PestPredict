"""Verify every selected source file against frozen manifests without decoding imagery."""

import json
from pathlib import Path
from pestpredict.expansion_data import ROOTS
from pestpredict.multidata import fingerprint, content_fingerprint


def main():
    root = Path("research/improvement")
    records = json.loads((root / "transfer_manifest.json").read_text())["records"]
    local = {
        r["id"]: r
        for r in json.loads(Path("data/processed/multidata-v4/cofly_holdout.local.json").read_text())
    }
    primary_count = len(records)
    extra_manifest = root / "weedmap_retrospective_holdout.json"
    if extra_manifest.exists():
        records += json.loads(extra_manifest.read_text())["records"]
    verified = []
    for r in records:
        source = r["source"]
        ident = r["id"]
        if source == "weedsgalore":
            base = Path(ROOTS[source]) / ident[:10]
            image = content_fingerprint([base / "images" / f"{ident}_{band}.png" for band in ["R", "G", "B"]])
            labels = fingerprint(base / "semantics" / f"{ident}.png")
        elif source == "weedmap":
            base = Path(ROOTS[source])
            image = content_fingerprint([base / part for part in r["images"]])
            labels = fingerprint(base / r["labels"])
        elif source == "cofly":
            base = Path("data/raw/cofly/CoFly-WeedDB")
            image = fingerprint(base / local[ident]["image"])
            labels = fingerprint(base / local[ident]["labels"])
        elif source == "we3ds":
            base = Path("data/raw/we3ds")
            image = fingerprint(base / "images" / f"{ident}.png")
            labels = fingerprint(base / "annotations/segmentation/SegmentationLabel" / f"{ident}.png")
        else:
            image = fingerprint(r["image"])
            labels = fingerprint(r["labels"])
        if image != r["content_sha256"] or labels != r["labels_sha256"]:
            raise ValueError(f"Frozen input changed: {source}/{ident}")
        verified.append(dict(source=source, id=ident, verified=True))
    out = dict(
        manifest_sha256=fingerprint(root / "transfer_manifest.json"),
        images_verified=len(verified),
        primary_images=primary_count,
        secondary_images=len(verified) - primary_count,
        source_files_unchanged=True,
        method="Exact byteSHA256;multi-bandWG composite matches original manifest;no imagery or coordinate export",
    )
    (root / "input_integrity.json").write_text(json.dumps(out, indent=2))
    print(out)


if __name__ == "__main__":
    main()
