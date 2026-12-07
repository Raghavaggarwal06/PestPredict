"""Install WeedRx models trained on Kaggle so PestPredict uses them.

    python scripts/import_weedrx.py --recall path/to/model_recall_rgb.pt --accurate path/to/model_accurate_rgb.pt

Optional: --recall-report / --accurate-report runs/<run>/report.json (adds the best epoch and test scores),
--trained-on weedsgalore-official (default) records that training used the official WeedsGalore split,
so scripts/evaluate.py accepts the model against the same test scenes as the U-Net baseline.

Writes models/weedrx/ (git-ignored, like every .pt in this repo):
  recall.pt / accurate.pt   weights stored in float16 (half the size, same predictions to ~1e-3)
  safe.json                 both models: a pixel is weed if EITHER passes its calibrated threshold
  recall.json, accurate.json  single-model manifests
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pestpredict.weedrx import FORMAT, file_sha256  # noqa: E402

OUT = ROOT / "models" / "weedrx"
OFFICIAL_RUN = ROOT / "results" / "unet_rgb" / "run.json"


def compact(src: Path, dest: Path) -> dict:
    info = torch.load(src, map_location="cpu", weights_only=True)
    for key in ("state_dict", "cfg", "bands", "thresholds"):
        if key not in info:
            raise ValueError(f"{src} is not a WeedRx export (missing '{key}'). Use runs/<run>/model_<run>.pt")
    info["state_dict"] = {k: (v.half() if v.is_floating_point() else v) for k, v in info["state_dict"].items()}
    torch.save(info, dest)
    return info


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--recall", type=Path, help="model_recall_rgb.pt from Kaggle")
    ap.add_argument("--accurate", type=Path, help="model_accurate_rgb.pt from Kaggle")
    ap.add_argument("--recall-report", type=Path)
    ap.add_argument("--accurate-report", type=Path)
    ap.add_argument("--trained-on", choices=["weedsgalore-official", "other"], default="weedsgalore-official",
                    help="'other' if training used extra datasets: evaluation will then refuse the baseline test")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    if not (a.recall or a.accurate):
        ap.error("give --recall and/or --accurate")
    a.out.mkdir(parents=True, exist_ok=True)

    members = {}
    for role, src, report in (("recall", a.recall, a.recall_report), ("accurate", a.accurate, a.accurate_report)):
        if not src:
            continue
        dest = a.out / f"{role}.pt"
        info = compact(src, dest)
        rep = json.loads(report.read_text()) if report and report.exists() else {}
        members[role] = {
            "file": dest.name, "role": role, "sha256": file_sha256(dest), "source_file": src.name,
            "encoder": info["cfg"]["model"].get("encoder"), "bands": info["bands"],
            "calibrated_threshold": info["thresholds"]["pixel"], "profile": info.get("profile"),
            "best_epoch": rep.get("best_epoch"),
            "test_pixel": (rep.get("test_by_source", {}).get("weedsgalore") or rep.get("test") or {}).get("pixel"),
        }
        print(f"{role:8s} {src.name} -> {dest} ({dest.stat().st_size / 1e6:.0f} MB, "
              f"threshold {info['thresholds']['pixel']:.3f}, bands {info['bands']})")

    bands = {tuple(m["bands"]) for m in members.values()}
    if len(bands) != 1:
        raise SystemExit("Recall and accurate models must use the same bands")
    bands = list(bands.pop())

    if a.trained_on == "weedsgalore-official":
        prov = json.loads(OFFICIAL_RUN.read_text())["provenance"]
        provenance = {"split_sha256": prov["split_sha256"], "scenes": prov["scenes"],
                      "split_strategy": "WeedsGalore official splits (same split files as the U-Net baseline); "
                                        "WeedRx trained on Kaggle"}
    else:
        provenance = {"split_sha256": None, "scenes": {"train": []},
                      "split_strategy": "extra datasets; not comparable with the WeedsGalore baseline"}

    config = {
        "architecture": "weedrx-segformer", "in_channels": len(bands), "num_classes": 3, "bands": bands,
        "weed_class": 2, "patch_size": 256, "overlap": 64, "threshold": 0.5, "exclude_black": True,
        "threshold_note": "0.5 = each member's calibrated threshold (see weedrx.py)",
    }
    modes = {"safe": ["recall", "accurate"], "recall": ["recall"], "accurate": ["accurate"]}
    for mode, roles in modes.items():
        chosen = [members[r] for r in roles if r in members]
        if len(chosen) != len(roles):
            (a.out / f"{mode}.json").unlink(missing_ok=True)
            continue
        epochs = [m["best_epoch"] for m in chosen]
        manifest = {"format": FORMAT, "version": 1, "mode": mode, "members": chosen, "config": config,
                    "provenance": provenance, "epoch": epochs[0] if len(epochs) == 1 else epochs}
        (a.out / f"{mode}.json").write_text(json.dumps(manifest, indent=2))
        print(f"wrote {a.out / (mode + '.json')}")


if __name__ == "__main__":
    main()
