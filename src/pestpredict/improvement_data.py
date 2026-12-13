"""Existing-label experiments: explicit spatial roles and partial-label semantics.

Internal target3 means verified nonweed with unknown crop/soil, NOT a fourth
semantic prediction class. Coordinates and coordinate-bearing filenames stay local.
"""

from __future__ import annotations
import json
import random
from pathlib import Path
import numpy as np
from PIL import Image
import torch
from torch.utils.data import Dataset
from .expansion_data import read_expansion
from .multidata import fingerprint, map_labels, read_cofly_binary

NONWEED = 3
WE3DS_CROPS = {2, 5, 6, 11, 14, 15, 18}
WE3DS_MAPPING = {i: 255 if i == 0 else 0 if i == 1 else 1 if i in WE3DS_CROPS else 2 for i in range(19)}


def read_source(row):
    source = row["source"]
    if source == "we3ds":
        root = Path("data/raw/we3ds")
        image = root / "images" / (row["id"] + ".png")
        labels = root / "annotations/segmentation/SegmentationLabel" / (row["id"] + ".png")
        if fingerprint(image) != row["content_sha256"] or fingerprint(labels) != row["labels_sha256"]:
            raise ValueError("WE3DSsource changed")
        with Image.open(image) as im:
            if im.mode != "RGB":
                raise ValueError("ExpectedgenuineRGB")
            x = np.array(im).transpose(2, 0, 1).astype(np.float32) / 255
        with Image.open(labels) as im:
            y = map_labels(np.array(im), WE3DS_MAPPING)
        if x.shape[1:] != y.shape:
            raise ValueError("Image/maskalignment changed")
        return x, y
    if source == "cofly":
        root = Path("data/raw/cofly/CoFly-WeedDB")
        matches = list((root / "images").glob(row["id"] + "_*png"))
        if len(matches) != 1:
            raise ValueError("AmbiguousCoFly imageID")
        image = matches[0]
        labels = root / "labels_1d" / image.name
        if fingerprint(image) != row["content_sha256"] or fingerprint(labels) != row["labels_sha256"]:
            raise ValueError("CoFlysourcechanged")
        local = dict(row, image=str(image.relative_to(root)), labels=str(labels.relative_to(root)))
        x, truth = read_cofly_binary(local, root)
        return x, np.where(truth, 2, NONWEED).astype(np.uint8)
    return read_expansion(row)


def scale_factor(row, canonical=False):
    if not canonical:
        return 1.0
    if row.get("gsd_m"):
        return row["gsd_m"] / 0.0025
    # UnknownGSD sources: appearance scale only,never stated as calibration.
    return 0.25 if row["source"] == "carrotweed" else 0.5 if row["source"] == "cofly" else 1.0


def resize_pair(x, y, factor):
    if factor == 1:
        return x.copy(), y.copy()
    import cv2

    h, w = y.shape
    shape = (max(1, round(w * factor)), max(1, round(h * factor)))
    image = cv2.resize(
        x.transpose(1, 2, 0), shape, interpolation=cv2.INTER_AREA if factor < 1 else cv2.INTER_LINEAR
    ).transpose(2, 0, 1)
    target = cv2.resize(y, shape, interpolation=cv2.INTER_NEAREST)
    return np.ascontiguousarray(image, dtype=np.float32), target


def build_manifest(include_transfer=True):
    old = json.loads(Path("data/processed/multidata-v4/manifest.json").read_text())
    records = []
    for r in old["scenes"]:
        if r["source"] != "weedsgalore":
            continue
        records.append(
            dict(
                r,
                field_group="potsdam-maize",
                spatial_unit="WG-official-" + r["split"],
                split_kind="official_within_field_spatial",
                task="semantic",
            )
        )
    if include_transfer:
        expansion = json.loads(Path("research/expansion/dataset_manifest.json").read_text())
        for r in expansion["scenes"]:
            if r["source"] not in ("phenobench", "carrotweed", "lcas_carrots", "lcas_onions"):
                continue
            split = "val" if r["source"] == "lcas_onions" else "train"
            records.append(
                dict(
                    r,
                    split=split,
                    spatial_unit=r["field_group"],
                    split_kind="complete_collection",
                    task="semantic",
                )
            )
        for r in json.loads(Path("research/improvement/cofly_spatial_plan.json").read_text())["rows"]:
            if r["split"] == "excluded_buffer":
                continue
            records.append(
                dict(r, split_kind="buffered_within_field_spatial", spatial_unit=r["spatial_unit"])
            )
        for r in json.loads(Path("research/improvement/we3ds_split_plan.json").read_text())["rows"]:
            if r["split"] == "excluded_buffer":
                continue
            root = Path("data/raw/we3ds")
            image = root / "images" / (r["id"] + ".png")
            label = root / "annotations/segmentation/SegmentationLabel" / (r["id"] + ".png")
            records.append(
                dict(
                    r,
                    source="we3ds",
                    field_group=r["group"],
                    spatial_unit="we3ds-" + str(r["year"]) + "-" + r["spatial_block"],
                    split_kind="fresh_complete_site"
                    if r["split"] == "test"
                    else "buffered_within_field_spatial",
                    task="semantic",
                    gsd_m=0.0004,
                    content_sha256=fingerprint(image),
                    labels_sha256=fingerprint(label),
                )
            )
    return validate_manifest(records)


def validate_manifest(records):
    identities = set()
    hashes = {}
    units = {}
    for r in records:
        if r["split"] not in ("train", "val", "test"):
            raise ValueError("Invalidsplit")
        key = (r["source"], r["id"])
        if key in identities:
            raise ValueError("Duplicatesourceimage")
        identities.add(key)
        if r.get("content_sha256") in hashes and hashes[r["content_sha256"]] != r["split"]:
            raise ValueError("Duplicateimagecrossessplits")
        hashes[r["content_sha256"]] = r["split"]
        unit = (r["source"], r["spatial_unit"])
        if unit in units and units[unit] != r["split"]:
            raise ValueError("Spatialunitcrossessplits")
        units[unit] = r["split"]
        if r["source"] == "we3ds" and r["year"] == 2021 and r["split"] != "test":
            raise ValueError("Freshsiteleakedintotraining")
        if r["source"] == "cofly" and r.get("task") != "binary_weed_nonweed":
            raise ValueError("CoFlycannotinventcrop/soillabels")
    return records


def prepare_manifest(transfer=False):
    records = build_manifest(transfer)
    result = {
        "version": 1,
        "records": records,
        "protocol_sha256": fingerprint("research/improvement/protocol.json"),
        "source_roles": "Spatial within-field WG/CoFly/WE2020;whole LCASonion validation;whole WE2021heldoutsite. Historicaltestroles explicitly retired where reused for training.",
    }
    out = Path(
        "research/improvement/transfer_manifest.json"
        if transfer
        else "research/improvement/corn_manifest.json"
    )
    if out.exists():
        raise FileExistsError("Neveroverwritemanifest")
    out.write_text(json.dumps(result, indent=2))
    return result


class SceneCrops(Dataset):
    def __init__(self, records, size=256, canonical=False):
        self.records = [r for r in records if r["split"] == "train"]
        self.size = size
        self.canonical = canonical
        self.cache = []
        self.class_pixels = np.zeros(4, np.int64)
        for r in self.records:
            x, y = read_source(r)
            x, y = resize_pair(x, y, scale_factor(r, canonical))
            self.cache.append((x, y))
            self.class_pixels += np.bincount(y[y != 255], minlength=4)
        self.foreground = [{c: np.argwhere(y == c) for c in (1, 2)} for _, y in self.cache]

    def __len__(self):
        return len(self.records)

    def weights(self, masses):
        counts = {s: sum(r["source"] == s for r in self.records) for s in masses}
        if set(counts) != {r["source"] for r in self.records} or any(v == 0 for v in counts.values()):
            raise ValueError("Missingsamplingsource")
        return [masses[r["source"]] / counts[r["source"]] for r in self.records]

    def __getitem__(self, index):
        x, y = self.cache[index]
        size = self.size
        positions_by_class = self.foreground[index]
        if self.canonical:
            factor = (
                random.uniform(0.5, 2.0)
                if self.records[index]["source"] == "carrotweed"
                else random.uniform(0.8, 1.25)
            )
            x, y = resize_pair(x, y, factor)
            positions_by_class = {c: np.argwhere(y == c) for c in (1, 2)}
        h, w = y.shape
        # Centers use verifiedtraininglabels,never modelpredictions.
        u = random.random()
        cls = 2 if u < 0.4 else 1 if u < 0.7 else None
        positions = positions_by_class.get(cls, []) if cls else []
        if len(positions):
            r, c = positions[random.randrange(len(positions))]
            r = int(r) - size // 2
            c = int(c) - size // 2
        else:
            r = random.randrange(max(1, h - size + 1))
            c = random.randrange(max(1, w - size + 1))
        r = max(0, min(r, max(0, h - size)))
        c = max(0, min(c, max(0, w - size)))
        xx = np.zeros((3, size, size), np.float32)
        yy = np.full((size, size), 255, np.uint8)
        coverage = np.zeros((size, size), bool)
        hh, ww = min(size, h - r), min(size, w - c)
        xx[:, :hh, :ww] = x[:, r : r + hh, c : c + ww]
        yy[:hh, :ww] = y[r : r + hh, c : c + ww]
        coverage[:hh, :ww] = True
        k = random.randrange(4)
        xx = np.rot90(xx, k, axes=(1, 2))
        yy = np.rot90(yy, k)
        coverage = np.rot90(coverage, k)
        if random.random() < 0.5:
            xx = xx[:, :, ::-1]
            yy = yy[:, ::-1]
            coverage = coverage[:, ::-1]
        gains = np.array([random.uniform(0.9, 1.1) for _ in range(3)], np.float32)[:, None, None]
        xx = np.clip(
            np.clip(xx * gains * random.uniform(0.8, 1.2) + random.uniform(-0.025, 0.025), 0, 1)
            ** random.uniform(0.8, 1.2),
            0,
            1,
        )
        # Annotationvoid must retain RGBcontext. Onlytruepadding iszeroed.
        xx[:, ~coverage] = 0
        return torch.from_numpy(np.ascontiguousarray(xx)), torch.from_numpy(
            np.ascontiguousarray(yy, dtype=np.int64)
        )
