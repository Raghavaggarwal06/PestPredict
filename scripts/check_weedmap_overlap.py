"""Feature-match RGB map overviews to flag repeated imagery across map groups.

Positive matches are a leakage warning; no matches do NOT prove disjoint fields.
Requires the optional opencv-python-headless package. No labels are inspected.
"""

import argparse
from itertools import combinations
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

LAYOUT = {"000": (17, 13), "001": (16, 11), "002": (18, 14), "003": (17, 12), "004": (13, 9)}


def audit(root, output):
    cv2.setNumThreads(2)
    cv2.setRNGSeed(42)
    features = {}
    for group, (rows, cols) in LAYOUT.items():
        # Row-major frame indexing is documented by ETH's tile reconstruction
        # script. Only 1/2-resolution thumbnails are assembled, never full maps.
        image = np.zeros((rows * 180, cols * 240), np.uint8)
        for path in (Path(root) / group / "tile" / "RGB").glob("*.png"):
            index = int(path.stem[5:])
            r, c = divmod(index, cols)
            if r >= rows:
                raise ValueError("Unexpected frame outside documented map grid")
            with Image.open(path) as tile:
                a = np.asarray(tile.convert("L").resize((240, 180), Image.Resampling.BILINEAR))
            image[r * 180 : (r + 1) * 180, c * 240 : (c + 1) * 240] = a
        points, descriptors = cv2.SIFT_create(nfeatures=15000).detectAndCompute(
            image, (image > 0).astype(np.uint8)
        )
        features[group] = points, descriptors
    results = []
    for a, b in combinations(LAYOUT, 2):
        ka, da = features[a]
        kb, db = features[b]
        matches = cv2.FlannBasedMatcher(dict(algorithm=1, trees=5), dict(checks=80)).knnMatch(da, db, k=2)
        good = [m for m, n in matches if m.distance < 0.65 * n.distance]
        inliers = 0
        spatial_span = 0.0
        if len(good) >= 4:
            pa = np.float32([ka[m.queryIdx].pt for m in good])
            pb = np.float32([kb[m.trainIdx].pt for m in good])
            homography, mask = cv2.findHomography(pa, pb, cv2.RANSAC, 3.0)
            if homography is not None:
                accepted = mask.ravel().astype(bool)
                inliers = int(accepted.sum())
                spatial_span = float(np.ptp(pa[accepted, 0]) * np.ptp(pa[accepted, 1]))
        results.append(
            {
                "map_a": a,
                "map_b": b,
                "ratio_test_matches": len(good),
                "ransac_inliers": inliers,
                "inlier_source_span_px2": spatial_span,
                "repeated_content_warning": inliers >= 20
                and inliers / max(len(good), 1) >= 0.25
                and spatial_span >= 10000,
            }
        )
    report = {
        "method": "SIFT on half-resolution row-major RGB map overviews; ratio 0.65; RANSAC 3px",
        "opencv_version": cv2.__version__,
        "seed": 42,
        "pairs": results,
        "limitation": "Negative feature matches cannot prove non-overlap or establish physical-field independence.",
    }
    Path(output).write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="data/raw/weedmap/RedEdge")
    parser.add_argument("--output", default="research/multidata/overlap_audit.json")
    args = parser.parse_args()
    audit(args.root, args.output)
