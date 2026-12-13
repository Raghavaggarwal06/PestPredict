"""Reproduce sanitized pretraining roles from local metadata; never publish GPS."""

import csv
import numpy as np
import math
import datetime
import collections
import json
import pathlib
import hashlib

rows = list(csv.DictReader(open("data/raw/we3ds_metadata/info.csv"), delimiter=";"))
for r in rows:
    r["year"] = datetime.datetime.strptime(r["date"], "%d.%m.%Y").year
coords = np.array([[float(r["lon"]), float(r["lat"])] for r in rows])
ok = np.isfinite(coords).all(1)
mean = np.nanmean(coords, axis=0)
xy = (coords - mean) * np.array([111320 * math.cos(math.radians(mean[1])), 111320])
i0 = np.array([i for i, r in enumerate(rows) if r["year"] == 2020])
i1 = np.array([i for i, r in enumerate(rows) if r["year"] == 2021])
a = xy[i0]
b = xy[i1[ok[i1]]]
minimum = min(float(np.sqrt(((b - v) ** 2).sum(1)).min()) for v in a)
assert minimum > 100 and ok[i0].all()
boundary = float(np.quantile(a[:, 0], 0.75))
roles = []
for i in i0:
    split = "train" if xy[i, 0] < boundary - 5 else "val" if xy[i, 0] > boundary + 5 else "excluded_buffer"
    roles.append(
        dict(
            id=pathlib.Path(rows[i]["dst_filename"]).stem,
            date=rows[i]["date"],
            year=2020,
            split=split,
            group="we3ds-2020-site",
            spatial_block="west" if split == "train" else "east" if split == "val" else "buffer",
        )
    )
bydate = {}
for i in i1:
    bydate.setdefault(rows[i]["date"], []).append(rows[i])
quotas = {d: 256 * len(v) / len(i1) for d, v in bydate.items()}
n = {d: math.floor(x) for d, x in quotas.items()}
for d in sorted(bydate, key=lambda d: (-(quotas[d] - n[d]), d))[: 256 - sum(n.values())]:
    n[d] += 1
for d, group in sorted(bydate.items()):
    group = sorted(group, key=lambda r: hashlib.sha256(f"42/{d}/{r['dst_filename']}".encode()).hexdigest())
    for r in group[: n[d]]:
        roles.append(
            dict(
                id=pathlib.Path(r["dst_filename"]).stem,
                date=d,
                year=2021,
                split="test",
                group="we3ds-2021-site",
                spatial_block="complete-field-holdout",
            )
        )
public = {
    "rows": roles,
    "rule": "Protocolfixedbeforeinference;metadata-basedspatialbands/campaignsplit;noGPScoordinatespublished",
    "site_minimum_centroid_sample_separation_m": minimum,
    "buffer_eachside_m": 5,
    "selected_counts": dict(collections.Counter(r["split"] for r in roles)),
    "original_year_counts": dict(collections.Counter(r["year"] for r in rows)),
    "missing_gps_rows": int((~ok).sum()),
}
pathlib.Path("research/improvement/we3ds_split_plan.json").write_text(json.dumps(public, indent=2))
print({k: v for k, v in public.items() if k != "rows"})
