"""Fixed native-scale probability ensembles, scored only on labeled corn scenes."""

import json
from pathlib import Path
import torch
from pestpredict.expansion_models import load_research_checkpoint
from pestpredict.improvement_data import read_source
from pestpredict.improvement_training import evaluate, predict_policy
from pestpredict.models import select_device
from pestpredict.multidata import fingerprint
from finish_improvement_study import eligible


def main():
    root = Path("research/improvement")
    lockpath = root / "ensemble_lock.json"
    if lockpath.exists():
        raise FileExistsError("Do not overwrite ensemble lock")
    manifest = root / "corn_manifest.json"
    records = json.loads(manifest.read_text())["records"]
    plan = json.loads((root / "ensemble_protocol.json").read_text())
    torch.set_num_threads(4)
    device = select_device("auto")
    paths = {
        "A": "results/multidata_B_v1/best.pt",
        **{n: f"results/improvement_{n}/best.pt" for n in ["S256", "S512"]},
    }
    base, _ = load_research_checkpoint(paths["A"], device)
    validation_rows = [r for r in records if r["split"] == "val"]
    cache = [read_source(r) for r in validation_rows]
    validation = {"A": evaluate(base, validation_rows, device, cache=cache)}
    for name, (_, specialist) in plan["models"].items():
        model, _ = load_research_checkpoint(paths[specialist], device)
        size = int(specialist[1:])

        def predictor(x, row, model=model, size=size):
            return (
                predict_policy(base, x, row, device, 256, "native")
                + predict_policy(model, x, row, device, size, "native")
            ) / 2

        validation[name] = evaluate(None, validation_rows, device, cache=cache, predictor=predictor)
        del predictor, model
        if device.type == "mps":
            torch.mps.empty_cache()
    status = {
        n: dict(zip(["eligible", "failures"], eligible(validation[n], validation["A"])))
        for n in plan["models"]
    }
    selected = max(
        plan["models"], key=lambda n: (status[n]["eligible"], validation[n]["macro_source_weed_f1"])
    )
    lock = dict(
        protocol_sha256=fingerprint(root / "ensemble_protocol.json"),
        manifest_sha256=fingerprint(manifest),
        components={n: dict(path=p, sha256=fingerprint(p)) for n, p in paths.items()},
        validation=validation,
        status=status,
        selected=selected,
        threshold=0.5,
        scope=plan["test"],
    )
    lockpath.write_text(json.dumps(lock, indent=2))
    tests = {}
    test_rows = [r for r in records if r["split"] == "test"]
    cache = [read_source(r) for r in test_rows]
    for name, (_, specialist) in plan["models"].items():
        model, _ = load_research_checkpoint(paths[specialist], device)
        size = int(specialist[1:])

        def predictor(x, row, model=model, size=size):
            return (
                predict_policy(base, x, row, device, 256, "native")
                + predict_policy(model, x, row, device, size, "native")
            ) / 2

        tests[name] = evaluate(None, test_rows, device, cache=cache, predictor=predictor)
        del predictor, model
        if device.type == "mps":
            torch.mps.empty_cache()
    (root / "ensemble_test_comparison.json").write_text(json.dumps(tests, indent=2))
    print(
        "Ensembles complete", selected, {n: r["macro_source_weed_f1"] for n, r in tests.items()}, flush=True
    )


if __name__ == "__main__":
    main()
