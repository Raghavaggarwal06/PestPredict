"""Execute staged training, validation-only selection, then one locked test pass.

Safe to resume completed stages; every test output is immutable. No deployment,
remote compute, private data or weight upload is performed by this coordinator.
"""

from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pestpredict.expansion_training import train_expansion, evaluate_checkpoint
from pestpredict.multidata import fingerprint

ROOT = Path("research/expansion")
BASELINE = "results/multidata_B_v1/best.pt"


def main():
    if not Path("data/processed/expansion-v1/manifest.json").exists():
        raise FileNotFoundError("Prepare and audit data before training")
    subprocess.run([sys.executable, "scripts/audit_expansion_payload.py"], check=True)
    baseline_dir = Path("results/expansion_A_val_central")
    if not baseline_dir.exists():
        evaluate_checkpoint(BASELINE, "val", baseline_dir, central=True)
    baseline = json.loads((baseline_dir / "metrics.json").read_text())
    models = {"A": BASELINE}
    runs = {}
    for name in ["B", "C"]:
        cfg = json.loads(Path(f"configs/expansion/{name}.json").read_text())
        out = Path(cfg["output"])
        if not (out / "run.json").exists():
            train_expansion(cfg)
        runs[name] = json.loads((out / "run.json").read_text())
        models[name] = str(out / "best.pt")
        print("COMPLETED", name, flush=True)
    c_hist = json.loads(Path("results/expansion_C_v1/history.json").read_text())
    c_selected = next(r for r in c_hist if r["validation_score"] == runs["C"]["best_validation_score"])
    trigger = c_selected["validation_score"] < 0.6 or c_selected["crop_false_positive_rate"] > 0.05
    decision = {
        "triggered": trigger,
        "rule": "C macro validationF1<0.6 OR crop-to-weedFP>0.05",
        "C_validation_f1": c_selected["validation_score"],
        "C_crop_false_positive_rate": c_selected["crop_false_positive_rate"],
        "test_consulted": False,
    }
    (ROOT / "D_decision.json").write_text(json.dumps(decision, indent=2))
    if trigger:
        cfg = json.loads(Path("configs/expansion/D.json").read_text())
        out = Path(cfg["output"])
        if not (out / "run.json").exists():
            train_expansion(cfg)
        runs["D"] = json.loads((out / "run.json").read_text())
        models["D"] = str(out / "best.pt")
    validation = {
        "A": {
            "weed_f1": baseline["macro_field_weed_f1"],
            "crop_fp": baseline["macro_field_crop_false_positive_rate"],
        }
    }
    for name, run in runs.items():
        history = json.loads(Path(run["config"]["output"], "history.json").read_text())
        best = next(r for r in history if r["validation_score"] == run["best_validation_score"])
        validation[name] = {"weed_f1": best["validation_score"], "crop_fp": best["crop_false_positive_rate"]}
    eligible = [n for n, v in validation.items() if n != "A" and v["crop_fp"] <= validation["A"]["crop_fp"]]
    candidate = max(eligible, key=lambda n: validation[n]["weed_f1"]) if eligible else None
    lock = dict(
        protocol_sha256=fingerprint(ROOT / "protocol.json"),
        manifest_sha256=fingerprint("data/processed/expansion-v1/manifest.json"),
        models={n: {"path": p, "sha256": fingerprint(p)} for n, p in models.items()},
        validation=validation,
        eligible_candidates=eligible,
        validation_selected_candidate=candidate,
        descriptive_best_validation=max(validation, key=lambda n: validation[n]["weed_f1"]),
        test_used_for_selection=False,
        deployment_eligible=False,
        reason="Fresh independent aerial test fields and clearcommercial/modelrights missing;numeric comparison cannot authorize deployment.",
    )
    if (ROOT / "locked_models.json").exists():
        if json.loads((ROOT / "locked_models.json").read_text()) != lock:
            raise ValueError("Existing test lock changed;stop")
    else:
        (ROOT / "locked_models.json").write_text(json.dumps(lock, indent=2))
    for name, path in models.items():
        # Native full-image validation reports are post-lock diagnostics, not selection.
        for split in ["val", "test"]:
            out = Path(f"results/expansion_{name}_{split}_native")
            if not (out / "metrics.json").exists():
                evaluate_checkpoint(path, split, out)
            (ROOT / f"{name}_{split}_native.json").write_text((out / "metrics.json").read_text())
        if name != "A":
            for filename in ["run.json", "history.json", "config.json", "provenance.json"]:
                (ROOT / f"{name}_{filename}").write_text(
                    Path(runs[name]["config"]["output"], filename).read_text()
                )
    (ROOT / "A_val_central.json").write_text((baseline_dir / "metrics.json").read_text())
    print("Locked study complete;no model deployed", flush=True)


if __name__ == "__main__":
    main()
