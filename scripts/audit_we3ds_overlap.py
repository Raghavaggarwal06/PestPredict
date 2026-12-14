"""Image-only overlap audit of the buffered WE3DS2020 training/validation roles."""

import csv
import json
import math
from pathlib import Path
import cv2
import numpy as np
from PIL import Image


def main():
    cv2.setNumThreads(2)
    cv2.setRNGSeed(42)
    rows = [
        r
        for r in json.loads(Path("research/improvement/we3ds_split_plan.json").read_text())["rows"]
        if r["split"] in ("train", "val")
    ]
    local = {
        Path(r["dst_filename"]).stem: r
        for r in csv.DictReader(open("data/raw/we3ds_metadata/info.csv"), delimiter=";")
    }
    roles = {r["id"]: r["split"] for r in rows}
    ids = sorted(roles)
    coords = np.array([[float(local[i]["lon"]), float(local[i]["lat"])] for i in ids])
    center = coords.mean(0)
    xy = (coords - center) * [111320 * math.cos(math.radians(center[1])), 111320]
    aa = [i for i, k in enumerate(ids) if roles[k] == "train"]
    bb = [i for i, k in enumerate(ids) if roles[k] == "val"]
    pairs = set()
    minimum = min(float(np.sqrt(((xy[bb] - xy[i]) ** 2).sum(1)).min()) for i in aa)
    for left, right in [(aa, bb), (bb, aa)]:
        for i in left:
            for j in sorted(right, key=lambda j: float(((xy[i] - xy[j]) ** 2).sum()))[:3]:
                pairs.add(tuple(sorted([ids[i], ids[j]])))
    features = {}
    detector = cv2.SIFT_create(nfeatures=2000)
    for ident in ids:
        with Image.open(Path("data/raw/we3ds/images") / (ident + ".png")) as im:
            a = np.array(im.convert("L").resize((640, 458)))
        features[ident] = detector.detectAndCompute(a, None)
    results = []
    for a, b in sorted(pairs):
        ka, da = features[a]
        kb, db = features[b]
        good = []
        inliers = 0
        span = 0.0
        if da is not None and db is not None and len(db) > 1:
            matches = cv2.BFMatcher().knnMatch(da, db, k=2)
            good = [
                m for pair in matches if len(pair) == 2 for m, n in [pair] if m.distance < 0.65 * n.distance
            ]
        if len(good) >= 4:
            pa = np.float32([ka[m.queryIdx].pt for m in good])
            pb = np.float32([kb[m.trainIdx].pt for m in good])
            hom, mask = cv2.findHomography(pa, pb, cv2.RANSAC, 3.0)
            if hom is not None:
                accepted = mask.ravel().astype(bool)
                inliers = int(accepted.sum())
                span = float(np.prod(np.ptp(pa[accepted], axis=0))) if inliers else 0.0
        results.append(
            dict(
                a=a,
                b=b,
                ratio_matches=len(good),
                inliers=inliers,
                span_px2=span,
                warning=inliers >= 20 and inliers / max(1, len(good)) >= 0.25 and span >= 10000,
            )
        )
    report = dict(
        method="640px grayscaleSIFT2000;ratio0.65;RANSAC3px;three nearest cross-region RGBimages in both directions",
        pairs=results,
        warnings=sum(r["warning"] for r in results),
        minimum_center_separation_m=minimum,
        scope="WE3DS2020spatialbands only;no labels/predictions inspected;negative matches cannot prove no overlap or field independence",
    )
    Path("research/improvement/we3ds_overlap_audit.json").write_text(json.dumps(report, indent=2))
    print("WE3DS pairs", len(results), "warnings", report["warnings"], "minimum m", minimum)
    if report["warnings"]:
        raise ValueError("Resolve repeated-image warning before transfertraining")


if __name__ == "__main__":
    main()
