"""Reproduce buffered CoFly roles; coordinates and full filenames remain local."""

import json
import numpy as np
import math
import re
import pathlib
import collections

rows = json.load(open("data/processed/multidata-v4/cofly_holdout.local.json"))
coords = np.array(
    [
        [
            float(re.search("Lon=([^,]+)", r["image"]).group(1)),
            float(re.search("Lat=([^,]+)", r["image"]).group(1)),
        ]
        for r in rows
    ]
)
center = coords.mean(0)
xy = (coords - center) * np.array([111320 * math.cos(math.radians(center[1])), 111320])
axis = int(np.argmax(np.ptp(xy, axis=0)))
v = xy[:, axis]
print("Relative fieldextent_m", np.ptp(xy, axis=0).round(1).tolist())
# Long-axis bands;20m total separation between retainedgroups.
q1, q2 = np.quantile(v, [0.6, 0.8])
out = []
for i, r in enumerate(rows):
    if v[i] < q1 - 10:
        split = "train"
    elif q1 + 10 < v[i] < q2 - 10:
        split = "val"
    elif v[i] > q2 + 10:
        split = "test"
    else:
        split = "excluded_buffer"
    out.append(
        dict(
            source="cofly",
            id=r["id"],
            split=split,
            field_group="cofly-entire-cotton-field",
            spatial_unit="long-axis-band-" + split,
            content_sha256=r["content_sha256"],
            labels_sha256=r["labels_sha256"],
            task="binary_weed_nonweed",
            gsd_m=None,
        )
    )
counts = collections.Counter(r["split"] for r in out)
print("Counts", dict(counts), "boundarygap_m", q2 - q1)
for a, b in [("train", "val"), ("val", "test"), ("train", "test")]:
    aa = xy[[i for i, r in enumerate(out) if r["split"] == a]]
    bb = xy[[i for i, r in enumerate(out) if r["split"] == b]]
    print(
        a,
        b,
        "minimumdistance_m",
        min(float(np.sqrt(((bb - p) ** 2).sum(1)).min()) for p in aa) if len(aa) and len(bb) else None,
    )
pathlib.Path("research/improvement/cofly_spatial_plan.json").write_text(
    json.dumps(
        {
            "rows": out,
            "counts": dict(counts),
            "buffer_eachside_m": 10,
            "axis": "longest relative projected axis",
            "split_quantiles": [0.6, 0.8],
            "scope": "Retrospective within-one-field spatialsplit;wholeCoFly retiredfromexternaltestrole;no preciseGPSpublished",
        },
        indent=2,
    )
)
