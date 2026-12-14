"""A strong prior multi-source model control; no new fitting or WeedMap test reuse."""

import argparse
import json
from pathlib import Path
import torch
from pestpredict.expansion_models import load_research_checkpoint
from pestpredict.improvement_data import read_source
from pestpredict.improvement_training import evaluate
from pestpredict.models import select_device
from pestpredict.multidata import fingerprint


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["validation", "test", "test_native"])
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()
    root = Path("research/improvement")
    lockpath = root / "prior_model_lock.json"
    path = "results/expansion_D_v1/best.pt"
    rows = json.loads((root / "transfer_manifest.json").read_text())["records"]
    torch.set_num_threads(2)
    device = select_device(args.device)
    model, info = load_research_checkpoint(path, device)
    if args.phase == "validation":
        if lockpath.exists():
            raise FileExistsError("Prior-model lock exists")
        if (root / "locked_models.json").exists():
            raise ValueError("Declare prior control before fresh-site testing")
        selected = [r for r in rows if r["split"] == "val"]
        cache = [read_source(r) for r in selected]
        validation = {}
        for policy in ["native", "gsd", "gsd_flip"]:
            print("Prior D validation", policy, flush=True)
            validation[policy] = evaluate(model, selected, device, 256, policy, cache)
        chosen = max(validation, key=lambda p: validation[p]["macro_source_weed_f1"])
        lock = dict(
            name="prior_D",
            checkpoint=path,
            sha256=fingerprint(path),
            manifest_sha256=fingerprint(root / "transfer_manifest.json"),
            policy=chosen,
            validation=validation,
            threshold=0.5,
            scope="Previously validation-selected multi-source ResNet18 model;trainedWG+WeedMap+Pheno,neverWE3DSorCoFly. New validation selects inference only. Do not test on WeedMap because it trained on that source.",
            selection="Maximum equalmacro source validationF1;existing-model control,not a promoted newcandidate",
            declared_before_fresh_test=True,
        )
        lockpath.write_text(json.dumps(lock, indent=2))
        print("Frozen prior D", chosen, flush=True)
    else:
        out = root / (
            "prior_model_test_native.json" if args.phase == "test_native" else "prior_model_test.json"
        )
        if out.exists():
            raise FileExistsError("Do not retune/rescore prior control")
        lock = json.loads(lockpath.read_text())
        if (
            fingerprint(path) != lock["sha256"]
            or fingerprint(root / "transfer_manifest.json") != lock["manifest_sha256"]
        ):
            raise ValueError("Frozen prior control changed")
        result = evaluate(
            model,
            [r for r in rows if r["split"] == "test"],
            device,
            256,
            "native" if args.phase == "test_native" else lock["policy"],
        )
        result["checkpoint_sha256"] = lock["sha256"]
        out.write_text(json.dumps(result, indent=2))
        print("Prior D test complete", flush=True)


if __name__ == "__main__":
    main()
