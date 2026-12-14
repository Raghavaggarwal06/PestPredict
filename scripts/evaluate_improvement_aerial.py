"""One fixed-policy retrospective aerial field diagnostic, using published masks."""

import json
from pathlib import Path
import torch
from pestpredict.expansion_models import load_research_checkpoint
from pestpredict.improvement_training import evaluate
from pestpredict.models import select_device
from pestpredict.multidata import fingerprint


def main():
    root = Path("research/improvement")
    out = root / "weedmap_test_comparison.json"
    if out.exists():
        raise FileExistsError("Do not re-score or tune the retrospective test")
    extra = json.loads((root / "additional_test_protocol.json").read_text())
    lock = json.loads((root / "locked_models.json").read_text())
    manifest = root / "weedmap_retrospective_holdout.json"
    if fingerprint(manifest) != extra["manifest_sha256"]:
        raise ValueError("Extra holdout changed")
    if fingerprint(root / "protocol.json") != extra["protocol_sha256"]:
        raise ValueError("Protocol changed")
    rows = json.loads(manifest.read_text())["records"]
    device = select_device("auto")
    torch.set_num_threads(4)
    results = {}
    for name in extra["model_names"]:
        info = lock["models"][name]
        path = info["path"]
        if fingerprint(path) != info["sha256"]:
            raise ValueError("Model changed")
        model, checkpoint = load_research_checkpoint(path, device)
        trained = checkpoint.get("provenance", {}).get("training_ids", []) + checkpoint.get(
            "provenance", {}
        ).get("all_training_ids", [])
        if any(i.startswith("weedmap/") for i in trained):
            raise ValueError("WeedMap-trained checkpoint cannot use this holdout")
        result = evaluate(model, rows, device, info["patch_size"], extra["policy"])
        result["checkpoint_sha256"] = info["sha256"]
        results[name] = result
        print(name, result["by_source"]["weedmap"]["f1"], flush=True)
        del model
        if device.type == "mps":
            torch.mps.empty_cache()
    out.write_text(
        json.dumps(
            dict(
                models=results,
                scope=extra["scope"],
                protocol_sha256=fingerprint(root / "additional_test_protocol.json"),
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
