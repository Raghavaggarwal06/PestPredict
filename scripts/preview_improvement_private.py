"""Local saved-crop comparison only; no original orthomosaic read or external upload."""

import html
import json
import time
from pathlib import Path
import numpy as np
from PIL import Image
import rasterio
import torch
from pestpredict.dhyan_demo import _write_raster
from pestpredict.expansion_models import load_research_checkpoint
from pestpredict.geospatial import generate_zones
from pestpredict.improvement_training import predict_policy
from pestpredict.models import select_device
from pestpredict.multidata import fingerprint
from pestpredict.preprocessing import RasterInput
from pestpredict.visualization import overlay


def main():
    root = Path("research/improvement")
    out = Path(".private/improvement_20261213")
    if out.exists():
        raise FileExistsError("Never overwrite private comparison")
    lock = json.loads((root / "locked_models.json").read_text())
    ens = json.loads((root / "ensemble_lock.json").read_text())
    corn = lock["corn_choice"]
    ensemble = ens["selected"]
    choices = [
        ("A", True, ens["validation"]["A"]["macro_source_weed_f1"]),
        (
            corn,
            lock["validation_status"][corn][lock["models"][corn]["policy"]]["eligible"],
            lock["validation_status"][corn][lock["models"][corn]["policy"]]["selection_score"],
        ),
        (ensemble, ens["status"][ensemble]["eligible"], ens["validation"][ensemble]["macro_source_weed_f1"]),
    ]
    selected = max(choices, key=lambda v: (v[1], v[2]))[0]
    # Native WG baselines are identified honestly; this does not replace the bundled model.
    names = ["A"] + ([selected] if selected != "A" else [corn])
    device = select_device("auto")
    torch.set_num_threads(4)
    models = {}
    required = {"A"}
    for name in names:
        if name.startswith("E"):
            required.add("S" + name[1:])
        else:
            required.add(name)
    for name in required:
        info = lock["models"][name]
        if fingerprint(info["path"]) != info["sha256"]:
            raise ValueError("Frozen checkpoint changed")
        models[name] = load_research_checkpoint(info["path"], device)[0]
    out.mkdir(parents=True)
    records = []
    start = time.monotonic()
    cards = []
    for crop in sorted(Path(".private/dhyan_demo/regions").glob("DHYAN-R*/rgb.tif")):
        rid = crop.parent.name
        images = [f'<img src="../dhyan_demo/regions/{html.escape(rid)}/original.png" alt="Original RGB">']
        with RasterInput(crop) as src:
            x, valid = src.read()
            row = dict(
                source="private_unlabeled_corn",
                gsd_m=abs(src.ds.transform.a)
                if src.ds.crs and src.ds.crs.is_projected and src.ds.crs.linear_units in ("metre", "meter")
                else None,
            )
            for name in names:
                if name.startswith("E"):
                    other = "S" + name[1:]
                    p = (
                        predict_policy(models["A"], x, row, device, 256, "native")
                        + predict_policy(models[other], x, row, device, int(name[1:]), "native")
                    ) / 2
                else:
                    info = lock["models"][name]
                    policy = "native" if name == "A" else info["policy"]
                    p = predict_policy(models[name], x, row, device, info["patch_size"], policy)
                folder = out / name / rid
                folder.mkdir(parents=True)
                probability = np.where(valid, p[2], -9999).astype(np.float32)
                mask = np.where(valid, p[2] >= 0.5, 255).astype(np.uint8)
                _write_raster(folder / "probability.tif", probability, src.ds, "float32", -9999.0)
                _write_raster(folder / "mask.tif", mask, src.ds, "uint8", 255)
                Image.fromarray(overlay(x.transpose(1, 2, 0), mask == 1, valid)).save(folder / "overlay.png")
                zones, summary = generate_zones(
                    mask,
                    valid,
                    src.ds.transform,
                    src.ds.crs,
                    properties=dict(
                        model=name,
                        region_id=rid,
                        threshold=0.5,
                        status_note="UNVERIFIED research prediction;no expert groundtruth",
                    ),
                )
                (folder / "candidate_zones.geojson").write_text(json.dumps(zones))
                with rasterio.open(folder / "probability.tif") as check:
                    if check.crs != src.ds.crs or check.transform != src.ds.transform:
                        raise ValueError("Geography changed")
                    if not np.array_equal(check.read_masks(1) > 0, valid):
                        raise ValueError("Validity changed")
                records.append(
                    dict(
                        region_id=rid,
                        model=name,
                        predicted_share=float(((mask == 1) & valid).sum() / valid.sum()),
                        status="Unverified;not accuracy",
                        valid_pixels=int(valid.sum()),
                    )
                )
                images.append(f'<img src="{name}/{rid}/overlay.png" alt="Unverified {name} overlay">')
        cards.append(f"<section><h2>{rid}</h2><div>" + "".join(images) + "</div></section>")
    report = dict(
        selected_by_corn_validation=selected,
        displayed=names,
        seconds=time.monotonic() - start,
        regions=len(cards),
        records=records,
        scope="Unlabeled private saved512crops;no accuracy,weed confirmation,training or public redistribution;original files unchanged",
    )
    (out / "report.json").write_text(json.dumps(report, indent=2))
    (out / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>Private research comparison</title><style>body{font:16px system-ui;max-width:1500px;margin:2rem auto;background:#15231c;color:#eee}div{display:flex;gap:12px}img{width:31%;object-fit:contain}section{margin-bottom:30px}</style><h1>Private corn prediction comparison</h1><p>Local only. Original RGB; existing WG-only research baseline A; '
        + html.escape(names[-1])
        + ". Every overlay is UNVERIFIED. No expert labels or accuracy claims. Do not share until permissions are confirmed.</p>"
        + "".join(cards)
    )
    print("Saved local-only comparison:", out / "index.html", "regions", len(cards), "selected", selected)


if __name__ == "__main__":
    main()
