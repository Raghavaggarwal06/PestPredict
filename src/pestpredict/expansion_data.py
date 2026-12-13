"""Strict, separate adapters for the field-grouped expansion experiment."""

from __future__ import annotations
import hashlib
import json
import random
from pathlib import Path
import numpy as np
from PIL import Image
import torch
from torch.utils.data import Dataset
from .multidata import map_labels, fingerprint, read_record, augment_rgb
from .preprocessing import normalize, IGNORE

ROOTS = {"weedsgalore": "data/raw/weedsgalore-dataset", "weedmap": "data/raw/weedmap/RedEdge"}
PHENO_MAPPING = {0: 0, 1: 1, 2: 2, 3: 255, 4: 255}
CARROT_MAPPING = {0: 0, 1: 2, 2: 1}


def lcas_labels(raw):
    if raw.ndim != 3 or raw.shape[-1] != 3:
        raise ValueError("Expected LCAS RGB annotation colors")
    # Bosilj et al., JFR2020 Fig3: crop red, weed blue. Actual release
    # stores nonvegetation black. Pixels with BOTH class bits are ambiguous.
    mapping = {(0, 0, 0): 0, (255, 0, 0): 1, (0, 0, 255): 2, (255, 0, 255): 255}
    out = np.full(raw.shape[:2], 255, np.uint8)
    covered = np.zeros(out.shape, bool)
    for color, label in mapping.items():
        mask = np.all(raw == color, axis=-1)
        out[mask] = label
        covered |= mask
    if not covered.all():
        raise ValueError("Unknown LCAS annotation color")
    return out


def read_expansion(row):
    source = row["source"]
    if source in ROOTS:
        return read_record(row, ROOTS)
    for key, path_key in (("content_sha256", "image"), ("labels_sha256", "labels")):
        if row.get(key) and fingerprint(row[path_key]) != row[key]:
            raise ValueError("Source image/annotation changed after the manifest was frozen")
    with Image.open(row["image"]) as im:
        if im.mode != "RGB":
            raise ValueError("Only verified genuine RGB accepted")
        raw = np.array(im)
    with Image.open(row["labels"]) as im:
        labels = np.array(im)
    if source == "phenobench":
        target = map_labels(labels, PHENO_MAPPING)
    elif source == "carrotweed":
        target = map_labels(labels, CARROT_MAPPING)
    elif source.startswith("lcas_"):
        target = lcas_labels(labels)
    else:
        raise ValueError("No verified adapter for this dataset")
    if target.shape != raw.shape[:2]:
        raise ValueError("Image/mask alignment mismatch")
    return normalize(raw.transpose(2, 0, 1)), target


def validate_field_splits(rows):
    fields, identities, hashes = {}, set(), {}
    for r in rows:
        if r["split"] not in ("train", "val", "test", "legacy"):
            raise ValueError("Unknown split")
        key = (r["source"], r["id"])
        if key in identities:
            raise ValueError("Duplicate source scene")
        identities.add(key)
        if r["split"] == "legacy":
            continue
        group = r["field_group"]
        if group in fields and fields[group] != r["split"]:
            raise ValueError("Physical field/site crosses split")
        fields[group] = r["split"]
        for k in ("canonical_rgb_sha256", "content_sha256"):
            digest = r.get(k)
            if digest and digest in hashes and hashes[digest] != r["split"]:
                raise ValueError("Duplicate imagery crosses splits")
            if digest:
                hashes[digest] = r["split"]
    return rows


def selected_phenobench(paths, n=100, seed=42):
    groups = {}
    for p in paths:
        groups.setdefault(p.name[:5], []).append(p)
    if len(groups) != 3:
        raise ValueError("Unexpected PhenoBench acquisition dates")
    chosen = []
    for date, group in sorted(groups.items()):
        if len(group) < n:
            raise ValueError("Insufficient source images for fixed date sampling")
        chosen.extend(
            sorted(group, key=lambda p: hashlib.sha256(f"{seed}/{date}/{p.name}".encode()).hexdigest())[:n]
        )
    return chosen


def build_expansion_manifest(pheno="data/raw/phenobench"):
    old = json.loads(Path("data/processed/multidata-v4/manifest.json").read_text())
    rows = []
    for original in old["scenes"]:
        if original["split"] != "train":
            continue
        r = dict(
            original,
            field_group="potsdam-maize" if original["source"] == "weedsgalore" else "bonn-site-conservative",
        )
        rows.append(r)
    paths = list(Path(pheno).glob("**/train/images/*.png"))
    for image in selected_phenobench(paths):
        labels = image.parent.parent / "semantics" / image.name
        rows.append(
            dict(
                source="phenobench",
                id=image.stem,
                image=str(image),
                labels=str(labels),
                split="train",
                field_group="bonn-site-conservative",
                bands=["R", "G", "B"],
                gsd_m=0.001,
                content_sha256=fingerprint(image),
                labels_sha256=fingerprint(labels),
            )
        )
    for source, root in [("lcas_carrots", "data/raw/lcas_carrots"), ("lcas_onions", "data/raw/lcas_onions")]:
        images = sorted(Path(root).glob("**/*rgbreg*png"))
        if len(images) != 20:
            raise ValueError("Incomplete LCAS collection")
        for image in images:
            label = image.parent / ("truth_crop.png" if source == "lcas_carrots" else "truth.png")
            rows.append(
                dict(
                    source=source,
                    id=image.parent.name,
                    image=str(image),
                    labels=str(label),
                    split="val",
                    field_group=source + "-2017-entire-field",
                    bands=["R", "G", "B"],
                    gsd_m=0.0004,
                    content_sha256=fingerprint(image),
                    labels_sha256=fingerprint(label),
                )
            )
    for image in sorted(Path("data/raw/carrotweed/Images").glob("*.JPG")):
        labels = Path("data/raw/carrotweed/Weed_Plant_Masks") / (image.stem + "_mask.png")
        rows.append(
            dict(
                source="carrotweed",
                id=image.stem,
                image=str(image),
                labels=str(labels),
                split="test",
                field_group="negotino-carrots-entire-collection",
                bands=["R", "G", "B"],
                gsd_m=None,
                content_sha256=fingerprint(image),
                labels_sha256=fingerprint(labels),
            )
        )
    if sum(r["source"] == "carrotweed" for r in rows) != 39:
        raise ValueError("Incomplete Carrot-Weed collection")
    return validate_field_splits(rows)


def center_crop(x, y, size=1024):
    h, w = y.shape
    r = max(0, (h - size) // 2)
    c = max(0, (w - size) // 2)
    return x[:, r : r + size, c : c + size], y[r : r + size, c : c + size]


def prepare_expansion(out="data/processed/expansion-v1"):
    import cv2  # Optional training-audit extra; public app/tests do not require it.

    out = Path(out)
    if out.exists():
        raise FileExistsError("Never overwrite prepared research data")
    out.mkdir(parents=True)
    rows = build_expansion_manifest()
    tiles = []
    audit = []
    old = json.loads(Path("data/processed/multidata-v4/manifest.json").read_text())
    for t in old["tiles"]:
        tiles.append(dict(t, file=str(Path("data/processed/multidata-v4") / t["file"])))
    for row in rows:
        x, y = read_expansion(row)
        row["height"], row["width"] = y.shape
        row["class_pixels"] = np.bincount(y[y != IGNORE], minlength=3).tolist()
        canonical = np.rint(np.clip(x, 0, 1) * 65535).astype("<u2")
        row["canonical_rgb_sha256"] = hashlib.sha256(canonical.tobytes()).hexdigest()
        gray = cv2.resize(np.mean(x, axis=0), (32, 32))
        dct = cv2.dct(gray)[:8, :8].ravel()[1:]
        row["phash64"] = int(sum(int(v > np.median(dct)) << i for i, v in enumerate(dct)))
        audit.append(
            {
                k: row[k]
                for k in [
                    "source",
                    "id",
                    "split",
                    "field_group",
                    "canonical_rgb_sha256",
                    "phash64",
                    "class_pixels",
                ]
            }
        )
        if row["source"] == "phenobench":
            # All 16 non-overlapping native256 windows; no density-based deletion.
            for r in range(0, 1024, 256):
                for c in range(0, 1024, 256):
                    yy = y[r : r + 256, c : c + 256]
                    if not (yy != IGNORE).any():
                        continue
                    dest = out / "phenobench" / f"{row['id']}_{r}_{c}.npz"
                    dest.parent.mkdir(exist_ok=True)
                    np.savez_compressed(dest, image=x[:, r : r + 256, c : c + 256], mask=yy)
                    tiles.append(
                        dict(
                            file=str(dest),
                            scene=row["id"],
                            source="phenobench",
                            row=r,
                            col=c,
                            weed_pixels=int((yy == 2).sum()),
                            class_pixels=np.bincount(yy[yy != IGNORE], minlength=3).tolist(),
                        )
                    )
    validate_field_splits(rows)
    # A perceptual-hash screen is a flag, not proof of overlap or its absence.
    candidates = []
    for i, a in enumerate(audit):
        for b in audit[i + 1 :]:
            if a["split"] == b["split"]:
                continue
            distance = (a["phash64"] ^ b["phash64"]).bit_count()
            if distance <= 6:
                candidates.append(
                    {"a": [a["source"], a["id"]], "b": [b["source"], b["id"]], "distance": distance}
                )
    result = dict(
        version=1,
        scenes=rows,
        tiles=tiles,
        patch_size=256,
        protocol_sha256=fingerprint("research/expansion/protocol.json"),
        original_manifest_sha256=fingerprint("data/processed/multidata-v4/manifest.json"),
        duplicate_audit={
            "exact_cross_split_matches": 0,
            "near_duplicate_screen": "63 DCT perceptual bits; cross-split Hamming<=6 flagged; cannot prove absence of arbitrary partial overlap",
            "candidates": candidates,
            "field_grouping_primary_protection": True,
        },
    )
    (out / "manifest.json").write_text(json.dumps(result, indent=2))
    Path("research/expansion/dataset_manifest.json").write_text(json.dumps(result, indent=2))
    return result


class ExpansionTiles(Dataset):
    def __init__(self, manifest, strong=False):
        self.entries = manifest["tiles"]
        self.strong = strong

    def __len__(self):
        return len(self.entries)

    def __getitem__(self, i):
        with np.load(self.entries[i]["file"]) as z:
            x, y = z["image"].copy(), z["mask"].copy()
        if self.strong:
            import cv2

            scale = random.uniform(0.75, 1.5)
            size = max(32, round(256 * scale))
            xx = cv2.resize(x.transpose(1, 2, 0), (size, size), interpolation=cv2.INTER_LINEAR).transpose(
                2, 0, 1
            )
            yy = cv2.resize(y, (size, size), interpolation=cv2.INTER_NEAREST)
            if size < 256:
                x = np.zeros((3, 256, 256), np.float32)
                y = np.full((256, 256), IGNORE, np.uint8)
                o = (256 - size) // 2
                x[:, o : o + size, o : o + size] = xx
                y[o : o + size, o : o + size] = yy
            else:
                r = random.randrange(size - 256 + 1)
                c = random.randrange(size - 256 + 1)
                x = xx[:, r : r + 256, c : c + 256]
                y = yy[r : r + 256, c : c + 256]
        settings = (
            None
            if not self.strong
            else dict(
                rotations=[0, 90, 180, 270],
                horizontal_flip=0.5,
                brightness_gain=[0.8, 1.2],
                gamma=[0.65, 1.5],
                brightness_offset=[-0.025, 0.025],
                channel_gain=[0.75, 1.25],
            )
        )
        x, y = augment_rgb(x, y, settings=settings)
        return torch.from_numpy(x), torch.from_numpy(y.astype(np.int64))

    def sampling_weights(self, source_weights):
        w = np.array([1.5 if t["weed_pixels"] else 1 for t in self.entries], float)
        for s, factor in source_weights.items():
            ids = [i for i, t in enumerate(self.entries) if t["source"] == s]
            if not ids or factor <= 0:
                raise ValueError("Invalid source weights")
            w[ids] *= factor / w[ids].sum()
        return w
