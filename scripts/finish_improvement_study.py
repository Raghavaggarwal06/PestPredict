"""Finish the predeclared study; validation choice is frozen before fresh-site testing."""

from __future__ import annotations
import json
import time
from pathlib import Path
import torch
from pestpredict.expansion_models import load_research_checkpoint
from pestpredict.improvement_data import read_source, validate_manifest
from pestpredict.improvement_training import evaluate, train
from pestpredict.models import select_device
from pestpredict.multidata import fingerprint

ROOT = Path("research/improvement")
MODELS = {
    "A": ("results/multidata_B_v1/best.pt", 256),
    **{
        name: (f"results/improvement_{name}/best.pt", int(name[1:]))
        for name in ("S256", "S512", "T256", "T512")
    },
}
POLICIES = ("native", "gsd", "gsd_flip")


def eligible(candidate, baseline):
    failures = []
    for source, old in baseline["by_source"].items():
        new = candidate["by_source"][source]
        if (new["f1"] or 0) <= (old["f1"] or 0):
            failures.append(source + ":F1 does not improve")
        if (new["recall"] or 0) < (old["recall"] or 0) - 0.02:
            failures.append(source + ":recall drops >2pp")
        key = "false_positive_rate" if source == "cofly" else "crop_to_weed_false_positive_rate"
        if (new[key] or 0) > (old[key] or 0) + 0.01:
            failures.append(source + ":crop/nonweed false positives increase >1pp")
    return not failures, failures


def freeze_selection(validation, manifest):
    choices = {}
    status = {}
    baseline = validation["A"]["native"]
    for name, policies in validation.items():
        status[name] = {}
        candidates = []
        for policy, result in policies.items():
            # Corn specialists are only selected against their intended corn validation source.
            old = baseline
            new = result
            if name.startswith("S"):
                old = {"by_source": {"weedsgalore": baseline["by_source"]["weedsgalore"]}}
                new = {"by_source": {"weedsgalore": result["by_source"]["weedsgalore"]}}
            passed, failures = eligible(new, old)
            score = (
                result["by_source"]["weedsgalore"]["f1"]
                if name.startswith("S")
                else result["macro_source_weed_f1"]
            )
            status[name][policy] = dict(eligible=passed, failures=failures, selection_score=score)
            candidates.append((passed, score, policy))
        # If no candidate passes, retain the strongest validation diagnostic, explicitly ineligible.
        _, _, chosen = max(candidates)
        choices[name] = chosen
    corn = max(
        ("S256", "S512"),
        key=lambda n: (status[n][choices[n]]["eligible"], status[n][choices[n]]["selection_score"]),
    )
    transfer = max(
        ("T256", "T512"),
        key=lambda n: (status[n][choices[n]]["eligible"], status[n][choices[n]]["selection_score"]),
    )
    return dict(
        version=1,
        protocol_sha256=fingerprint(ROOT / "protocol.json"),
        manifest_sha256=fingerprint(manifest),
        models={
            name: dict(path=path, sha256=fingerprint(path), patch_size=size, policy=choices[name])
            for name, (path, size) in MODELS.items()
        },
        validation_status=status,
        corn_choice=corn,
        transfer_choice=transfer,
        threshold=0.5,
        test_policy="One pass after this file is created. No training or policy revision after fresh-site results.",
        scope="Selected means best validation diagnostic unless eligibility is true. No automatic operational deployment.",
    )


def main():
    torch.set_num_threads(4)
    while not Path("results/improvement_S512/run.json").exists():
        if (
            Path("results/improvement_specialists.log").exists()
            and "Traceback (most recent call last)" in Path("results/improvement_specialists.log").read_text()
        ):
            raise RuntimeError("Specialist training failed")
        time.sleep(10)
    if not (ROOT / "ensemble_test_comparison.json").exists():
        from evaluate_improvement_ensembles import main as ensembles

        ensembles()
    audit = json.loads((ROOT / "cofly_overlap_audit.json").read_text())
    if audit["warnings"]:
        raise ValueError("Overlap warnings unresolved")
    manifest = ROOT / "transfer_manifest.json"
    records = validate_manifest(json.loads(manifest.read_text())["records"])
    for name in ("T256", "T512"):
        if not Path(f"results/improvement_{name}/run.json").exists():
            cfg = json.loads(Path(f"configs/improvement/{name}.json").read_text())
            print("Starting", name, flush=True)
            train(cfg, manifest)
    device = select_device("auto")
    validation_rows = [r for r in records if r["split"] == "val"]
    cache = [read_source(r) for r in validation_rows]
    validation = {}
    for name, (path, size) in MODELS.items():
        model, info = load_research_checkpoint(path, device)
        validation[name] = {}
        for policy in POLICIES:
            print("Validation", name, policy, flush=True)
            result = evaluate(model, validation_rows, device, size, policy, cache)
            validation[name][policy] = result
            (ROOT / "validation_comparison.json").write_text(json.dumps(validation, indent=2))
        del model
        if device.type == "mps":
            torch.mps.empty_cache()
    # Preserve an unchanged native baseline alongside validation-optimized baseline inference.
    validation["A_native"] = {"native": validation["A"]["native"]}
    MODELS["A_native"] = MODELS["A"]
    lockpath = ROOT / "locked_models.json"
    if lockpath.exists():
        raise FileExistsError("Never rewrite a test lock")
    lock = freeze_selection(validation, manifest)
    lockpath.write_text(json.dumps(lock, indent=2))
    print("FROZEN before fresh test:", lock["corn_choice"], lock["transfer_choice"], flush=True)
    del cache
    test_rows = [r for r in records if r["split"] == "test"]
    results = {}
    # Fresh full masks are scored on their unchanged native grid; each model policy already locked.
    for name, (path, size) in MODELS.items():
        if fingerprint(path) != lock["models"][name]["sha256"]:
            raise ValueError("Checkpoint changed after lock")
        if (
            fingerprint(manifest) != lock["manifest_sha256"]
            or fingerprint(ROOT / "protocol.json") != lock["protocol_sha256"]
        ):
            raise ValueError("Study changed after lock")
        model, info = load_research_checkpoint(path, device)
        trained = set(info.get("provenance", {}).get("training_ids", []))
        if trained & {r["source"] + "/" + r["id"] for r in test_rows}:
            raise ValueError("Train/test ID leakage")
        print("Locked test", name, lock["models"][name]["policy"], flush=True)
        result = evaluate(model, test_rows, device, size, lock["models"][name]["policy"])
        result.update(checkpoint_sha256=fingerprint(path), checkpoint_epoch=info["epoch"])
        results[name] = result
        (ROOT / "test_comparison.json").write_text(json.dumps(results, indent=2))
        del model
        if device.type == "mps":
            torch.mps.empty_cache()
    # Compact public run records; checkpoints and image arrays stay ignored locally.
    runs = {
        name: json.loads(Path(f"results/improvement_{name}/run.json").read_text())
        for name in ("S256", "S512", "T256", "T512")
    }
    (ROOT / "runs.json").write_text(json.dumps(runs, indent=2))
    print("Study complete", flush=True)


if __name__ == "__main__":
    main()
