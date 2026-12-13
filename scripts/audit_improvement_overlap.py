"""Nearest-boundary CoFly RGB overlap audit; publish IDs, never source GPS paths."""

import json
import math
import re
from pathlib import Path
import cv2
import numpy as np
from PIL import Image


def main():
    cv2.setNumThreads(2)
    cv2.setRNGSeed(42)
    local = json.loads(Path("data/processed/multidata-v4/cofly_holdout.local.json").read_text())
    public = json.loads(Path("research/improvement/cofly_spatial_plan.json").read_text())["rows"]
    byid = {r["id"]: r for r in local}
    roles = {r["id"]: r["split"] for r in public if r["split"] != "excluded_buffer"}
    ids = sorted(roles)
    coords = np.array(
        [
            [
                float(re.search("Lon=([^,]+)", byid[i]["image"]).group(1)),
                float(re.search("Lat=([^,]+)", byid[i]["image"]).group(1)),
            ]
            for i in ids
        ]
    )
    center = coords.mean(0)
    xy = (coords - center) * [111320 * math.cos(math.radians(center[1])), 111320]
    pairs = set()
    for a, b in [("train", "val"), ("val", "test"), ("train", "test")]:
        aa = [i for i, k in enumerate(ids) if roles[k] == a]
        bb = [i for i, k in enumerate(ids) if roles[k] == b]
        # Three closest images in other region, in both directions.
        for left, right in [(aa, bb), (bb, aa)]:
            for i in left:
                for j in sorted(right, key=lambda j: float(((xy[i] - xy[j]) ** 2).sum()))[:3]:
                    pairs.add(tuple(sorted([ids[i], ids[j]])))
    features = {}
    detector = cv2.SIFT_create(nfeatures=2500)
    for ident in sorted({i for pair in pairs for i in pair}):
        with Image.open(Path("data/raw/cofly/CoFly-WeedDB") / byid[ident]["image"]) as im:
            a = np.array(im.convert("L").resize((640, 360)))
        features[ident] = detector.detectAndCompute(a, None)
    rows = []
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
        warning = inliers >= 20 and inliers / max(1, len(good)) >= 0.25 and span >= 10000
        rows.append(
            dict(
                a=a,
                b=b,
                roles=[roles[a], roles[b]],
                ratio_matches=len(good),
                inliers=inliers,
                span_px2=span,
                warning=warning,
            )
        )
    report = dict(
        method="Half-resolution SIFT2500,ratio0.65,RANSAC3px;three nearest cross-region images per retained image in both directions",
        pairs=rows,
        warnings=sum(r["warning"] for r in rows),
        limitation="Negative matches cannot prove disjoint image footprints. Buffered regions remain one physical field; no independent-field claim.",
        seed=42,
    )
    Path("research/improvement/cofly_overlap_audit.json").write_text(json.dumps(report, indent=2))
    print("pairs", len(rows), "warnings", report["warnings"])
    if report["warnings"]:
        raise ValueError("Cross-split overlap warning; do not start transfer training")


if __name__ == "__main__":
    main()
