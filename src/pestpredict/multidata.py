"""Verified class mappings and scene/group-first multi-source RGB datasets.

No heuristic vegetation labels, guessed bands, or random patch splits are used.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import random

import numpy as np
from PIL import Image
import torch
from torch.utils.data import Dataset

from .preprocessing import IGNORE, normalize, pad_tile, read_scene, starts

MAPPINGS = {
    "weedsgalore": {0: 0, 1: 1, 2: 2, 3: 2, 4: 2, 5: 2, 255: IGNORE},
    # ETH's redEdge_from_tile_to_ortho_ground_truth.m explicitly corrects
    # the known crop=10000 export bug to crop=1. Unknown IDs still raise.
    "weedmap": {0: 0, 1: 1, 2: 2, 10000: 1, 255: IGNORE},
}
WEEDMAP_GSD = {"000": 0.0104, "001": 0.0094, "002": 0.0096, "003": 0.0099, "004": 0.0107}
WEEDMAP_COMPONENT = "rheinbach-rededge-overlap-component"


def fingerprint(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def content_fingerprint(paths):
    return hashlib.sha256("".join(fingerprint(p) for p in paths).encode()).hexdigest()


def map_labels(raw, mapping):
    """Explicitly recognized uncertain labels become ignore; unexpected IDs raise."""
    if raw.ndim != 2 or not np.issubdtype(raw.dtype, np.integer):
        raise ValueError("Expected a two-dimensional indexed integer label map")
    unknown = set(np.unique(raw).tolist()) - set(mapping)
    if unknown:
        raise ValueError(f"Unverified label IDs: {sorted(unknown)}")
    target = np.full(raw.shape, IGNORE, np.uint8)
    for source, destination in mapping.items():
        if destination not in (0, 1, 2, IGNORE):
            raise ValueError("Unsupported destination class")
        target[raw == source] = destination
    return target


def map_weedmap_colors(raw):
    """Official annotation palette, not a classifier of green input vegetation.

    The downloaded indexed maps encode every green crop annotation as 10000,
    contrary to the README's crop=1 convention. ETH's conversion script confirms
    that export bug. This experiment uses the independently documented colors.
    """
    if raw.ndim != 3 or raw.shape[2] != 3 or raw.dtype != np.uint8:
        raise ValueError("Expected WeedMap RGB color ground truth")
    target = np.full(raw.shape[:2], IGNORE, np.uint8)
    matched = np.zeros(target.shape, bool)
    for color, label in [((0, 0, 0), 0), ((0, 255, 0), 1), ((255, 0, 0), 2)]:
        selected = (raw == color).all(axis=2)
        target[selected] = label
        matched |= selected
    if not matched.all():
        raise ValueError("Unverified WeedMap annotation color")
    return target


def validate_manifest(manifest):
    """Reject scene, duplicate-content and declared spatial-group split leakage."""
    assignments, identities, hashes = {}, set(), {}
    for row in manifest["scenes"]:
        split = row["split"]
        if split not in ("train", "val", "test") or row["source"] not in MAPPINGS:
            raise ValueError("Unsupported source or split")
        if row["source"] == "weedmap" and (row["group"] != WEEDMAP_COMPONENT or split != "train"):
            raise ValueError(
                "WeedMap maps overlap; rebuild with the entire acquisition component in training"
            )
        identity = row["source"], row["id"]
        if identity in identities:
            raise ValueError("Duplicate source scene")
        identities.add(identity)
        group = row["source"], row["group"]
        if group in assignments and assignments[group] != split:
            raise ValueError("Spatial/acquisition group crosses splits")
        assignments[group] = split
        digest = row.get("content_sha256")
        if digest and digest in hashes and hashes[digest] != split:
            raise ValueError("Duplicate scene content crosses splits")
        if digest:
            hashes[digest] = split
        if row["bands"] != ["R", "G", "B"]:
            raise ValueError("Only verified genuine RGB sources are accepted")
    return manifest


def read_record(record, roots):
    root = Path(roots[record["source"]])
    if record["source"] == "weedsgalore":
        return read_scene(root, record["id"])
    if record["source"] != "weedmap":
        raise ValueError("Source has no verified three-class pixel supervision")
    channels = []
    for relative in record["images"]:
        with Image.open(root / relative) as image:
            array = np.asarray(image)
        if array.ndim != 2:
            raise ValueError("Expected an aligned single-band WeedMap channel")
        channels.append(normalize(array[None])[0])
    x = np.stack(channels)
    with Image.open(root / record["labels"]) as image:
        # All-black color annotations may be PNG-optimized as grayscale; decode
        # their stored colors explicitly. This never transforms the input bands.
        raw = np.asarray(
            image.convert("RGB") if record.get("label_encoding") == "official_color_palette" else image
        )
        y = (
            map_weedmap_colors(raw)
            if record.get("label_encoding") == "official_color_palette"
            else map_labels(raw, MAPPINGS["weedmap"])
        )
    with Image.open(root / record["validity"]) as image:
        raw_validity = np.asarray(image)
    if not np.isin(raw_validity, [0, 255]).all():
        raise ValueError("Unverified WeedMap coverage-mask encoding")
    valid = raw_validity == record.get("mask_valid_value", 255)
    if x.shape[1:] != y.shape or valid.shape != y.shape:
        raise ValueError("RGB, label and validity shapes disagree")
    valid &= np.isfinite(x).all(axis=0)
    y[~valid] = IGNORE
    x[:, ~valid] = 0
    return x, y


def weedsgalore_records(root):
    root = Path(root)
    records, digests = [], {}
    for split in ("train", "val", "test"):
        path = root / "splits" / f"{split}.txt"
        digests[split] = fingerprint(path)
        scenes = path.read_text().splitlines()
        if not scenes:
            raise ValueError("Empty official WeedsGalore split")
        for scene in scenes:
            # Authors assign repeat locations together. Preserve their exact split,
            # rather than inventing a location mapping from unrelated frame IDs.
            records.append(
                {
                    "id": scene,
                    "source": "weedsgalore",
                    "split": split,
                    "group": "official-spatial-" + split,
                    "bands": ["R", "G", "B"],
                    "gsd_m": 0.0025,
                    "content_sha256": content_fingerprint(
                        [root / scene[:10] / "images" / f"{scene}_{b}.png" for b in ("R", "G", "B")]
                    ),
                    "labels_sha256": fingerprint(root / scene[:10] / "semantics" / f"{scene}.png"),
                }
            )
    if {r["id"] for r in records} != {p.stem for p in root.glob("*/semantics/*.png")}:
        raise ValueError("Official splits do not cover every WeedsGalore labeled scene")
    return records, digests


def build_manifest(weedsgalore_root, weedmap_root=None):
    records, digests = weedsgalore_records(weedsgalore_root)
    if weedmap_root:
        root = Path(weedmap_root)
        for labels in sorted(root.glob("**/*_GroundTruth_color.png")):
            group, frame = labels.name.split("_")[:2]
            if group not in WEEDMAP_GSD:
                continue
            base = labels.parent.parent
            images = [base / "tile" / band / f"{frame}.png" for band in ("R", "G", "B")]
            validity = base / "mask" / f"{frame}.png"
            if not all(p.is_file() for p in [*images, validity]):
                raise ValueError(f"Incomplete aligned WeedMap tile: {group}_{frame}")
            row = {
                "id": f"{group}_{frame}",
                "source": "weedmap",
                "split": "train",
                "group": WEEDMAP_COMPONENT,
                "map_id": group,
                "bands": ["R", "G", "B"],
                "gsd_m": WEEDMAP_GSD[group],
                "images": [str(p.relative_to(root)) for p in images],
                "labels": str(labels.relative_to(root)),
                "label_encoding": "official_color_palette",
                "validity": str(validity.relative_to(root)),
                # The actual ETH archive uses 0 inside coverage and 255 outside.
                # This is inverted relative to the archived README wording.
                "mask_valid_value": 0,
                "content_sha256": content_fingerprint(images),
                "labels_sha256": fingerprint(labels),
            }
            # Empty/nodata padding tiles are not supervised images. Check the
            # explicit coverage mask, not model predictions or vegetation amount.
            with Image.open(validity) as image:
                if not (np.asarray(image) == 0).any():
                    continue
            records.append(row)
    manifest = {
        "version": 2,
        "bands": ["R", "G", "B"],
        "classes": ["background", "crop", "weed"],
        "ignore_index": IGNORE,
        "threshold": 0.5,
        "normalization": "dtype_max",
        "weedsgalore_split_sha256": digests,
        "scenes": records,
        "split_policy": {
            "weedsgalore": "Official 104/26/26 scene split unchanged; one shared physical field.",
            "weedmap": "All five RedEdge maps 000-004 form one connected repeated-content component. "
            "All train; no WeedMap val/test. SIFT/RANSAC flags substantial cross-map overlap, including "
            "3906 inliers between 002/003. Author map split is unsuitable for independent evaluation here.",
            "cofly": "No three-class training. Entire 201 expert-masked cotton-field source is an "
            "external binary evaluation holdout; 165 images without masks remain unused.",
        },
    }
    return validate_manifest(manifest)


def cofly_holdout(root):
    """All expert-masked images, one entirely unseen field; never training data.

    Crop is inside CoFly's nonweed class, so these records cannot supply the
    unified soil/crop/weed training target. Unmasked images receive no fake mask.
    Precise original filenames stay in the ignored local manifest only.
    """
    root = Path(root)
    rows = []
    for labels in sorted((root / "labels_1d").glob("*.png")):
        image = root / "images" / labels.name
        if not image.is_file():
            raise ValueError("CoFly label has no matching image")
        rows.append(
            {
                "id": labels.name[:8],
                "source": "cofly",
                "split": "test",
                "group": "cofly-entire-cotton-field-flight",
                "bands": ["R", "G", "B"],
                "image": str(image.relative_to(root)),
                "labels": str(labels.relative_to(root)),
                "content_sha256": fingerprint(image),
                "labels_sha256": fingerprint(labels),
                "task": "weed-versus-nonweed; crop/soil not separable",
                "gsd_m": None,
            }
        )
    if not rows or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Missing or duplicated CoFly holdout")
    return rows


def read_cofly_binary(row, root):
    with Image.open(Path(root) / row["image"]) as image:
        array = np.asarray(image)
    if array.ndim != 3 or array.shape[2] != 3 or array.dtype != np.uint8:
        raise ValueError("Expected verified CoFly uint8 RGB")
    with Image.open(Path(root) / row["labels"]) as image:
        raw = np.asarray(image)
    if raw.ndim != 2 or raw.shape != array.shape[:2] or not np.isin(raw, [0, 1, 2, 3]).all():
        raise ValueError("Unverified CoFly binary evaluation labels")
    return normalize(np.moveaxis(array, -1, 0)), raw > 0


def prepare_tiles(manifest, roots, output, size=256):
    output = Path(output)
    if output.exists():
        raise FileExistsError("Choose a new prepared directory")
    output.mkdir(parents=True)
    entries, scene_records = [], []
    for row in manifest["scenes"]:
        x, y = read_record(row, roots)
        row = dict(
            row,
            height=y.shape[0],
            width=y.shape[1],
            class_pixels=np.bincount(y[y != IGNORE], minlength=3).tolist(),
        )
        scene_records.append(row)
        # Only training tiles are cached. Full scenes are used for val/test so
        # padded/overlapping pixels cannot be counted several times.
        if row["split"] != "train":
            continue
        for r in starts(y.shape[0], size):
            for c in starts(y.shape[1], size):
                xx, yy = pad_tile(x[:, r : r + size, c : c + size], y[r : r + size, c : c + size], size)
                if not (yy != IGNORE).any():
                    continue
                relative = f"{row['source']}/{row['id']}_{r}_{c}.npz"
                dest = output / relative
                dest.parent.mkdir(exist_ok=True)
                np.savez_compressed(dest, image=xx, mask=yy)
                entries.append(
                    {
                        "file": relative,
                        "scene": row["id"],
                        "source": row["source"],
                        "row": r,
                        "col": c,
                        "weed_pixels": int((yy == 2).sum()),
                        "class_pixels": np.bincount(yy[yy != IGNORE], minlength=3).tolist(),
                    }
                )
    result = dict(manifest, scenes=scene_records, tiles=entries, patch_size=size)
    (output / "manifest.json").write_text(json.dumps(result, indent=2))
    return result


def augment_rgb(x, y, rng=random, settings=None):
    settings = settings or {
        "rotations": [0, 90, 180, 270],
        "horizontal_flip": 0.5,
        "brightness_gain": [0.8, 1.2],
        "gamma": [0.8, 1.2],
        "brightness_offset": [-0.025, 0.025],
        "channel_gain": [0.9, 1.1],
    }
    rotations = settings["rotations"]
    if not rotations or any(angle % 90 for angle in rotations):
        raise ValueError("Augmentation rotations must be multiples of 90 degrees")
    k = rotations[rng.randrange(len(rotations))] // 90
    x, y = np.rot90(x, k, axes=(1, 2)), np.rot90(y, k)
    if rng.random() < settings["horizontal_flip"]:
        x, y = x[:, :, ::-1], y[:, ::-1]
    # Photometric changes touch RGB only; they neither relabel vegetation nor
    # resample/guess physical ground resolution. Parameters are logged in config.
    gain, gamma, offset = (
        rng.uniform(*settings[key]) for key in ("brightness_gain", "gamma", "brightness_offset")
    )
    colors = np.array([rng.uniform(*settings["channel_gain"]) for _ in range(3)], np.float32)[:, None, None]
    x = np.clip(np.clip(x * gain * colors + offset, 0, 1) ** gamma, 0, 1).astype(np.float32)
    x[:, y == IGNORE] = 0
    return np.ascontiguousarray(x), np.ascontiguousarray(y)


class MultiSourceTiles(Dataset):
    def __init__(self, directory, sources, augment=True, augmentation=None):
        self.root = Path(directory)
        self.manifest = validate_manifest(json.loads((self.root / "manifest.json").read_text()))
        self.entries = [r for r in self.manifest["tiles"] if r["source"] in sources]
        if not self.entries:
            raise ValueError("No verified training tiles for selected sources")
        self.augment = augment
        self.augmentation = augmentation

    def __len__(self):
        return len(self.entries)

    def __getitem__(self, index):
        with np.load(self.root / self.entries[index]["file"]) as data:
            x, y = data["image"].copy(), data["mask"].copy()
        if self.augment:
            x, y = augment_rgb(x, y, settings=self.augmentation)
        return torch.from_numpy(x), torch.from_numpy(y.astype(np.int64))

    def sampling_weights(self, weed_boost=1.5, source_weights=None):
        # Each source gets equal probability mass, then a bounded positive-tile
        # boost within that source. C has the same updates/epoch as B.
        weights = np.array([weed_boost if r["weed_pixels"] else 1 for r in self.entries], float)
        for source in {r["source"] for r in self.entries}:
            indexes = [i for i, r in enumerate(self.entries) if r["source"] == source]
            weights[indexes] /= weights[indexes].sum()
            factor = 1 if source_weights is None else source_weights[source]
            if not np.isfinite(factor) or factor <= 0:
                raise ValueError("Source sampling weights must be finite and positive")
            weights[indexes] *= factor
        return weights
