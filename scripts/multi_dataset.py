"""Prepare, train and evaluate the recorded RGB multi-dataset ablation."""

import argparse
import json
from pathlib import Path

import yaml

from pestpredict.multidata import build_manifest, prepare_tiles
from pestpredict.multitraining import evaluate_binary_holdout, evaluate_experiment, train_experiment


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "train", "evaluate", "evaluate-cofly"])
    parser.add_argument("--weedsgalore", default="data/raw/weedsgalore-dataset")
    parser.add_argument("--weedmap")
    parser.add_argument("--cofly", default="data/raw/cofly/CoFly-WeedDB")
    parser.add_argument("--prepared", default="data/processed/multidata-v4")
    parser.add_argument("--output")
    parser.add_argument("--config", default="configs/multi_dataset.yaml")
    parser.add_argument("--checkpoint")
    parser.add_argument("--sources", nargs="+", choices=["weedsgalore", "weedmap"])
    parser.add_argument("--device", choices=["mps", "cpu"])
    args = parser.parse_args()
    roots = {"weedsgalore": args.weedsgalore, "weedmap": args.weedmap}
    if args.action == "prepare":
        manifest = build_manifest(args.weedsgalore, args.weedmap)
        result = prepare_tiles(manifest, roots, args.prepared)
        print(json.dumps({"scenes": len(result["scenes"]), "training_tiles": len(result["tiles"])}))
    elif args.action == "train":
        cfg = yaml.safe_load(Path(args.config).read_text())
        if args.sources:
            cfg["sources"] = args.sources
        if args.device:
            cfg["device"] = args.device
        print(json.dumps(train_experiment(args.prepared, roots, args.output, cfg), indent=2))
    elif args.action == "evaluate":
        print(
            json.dumps(
                evaluate_experiment(args.prepared, roots, args.checkpoint, args.output, args.device or "cpu"),
                indent=2,
            )
        )
    else:
        records = json.loads((Path(args.prepared) / "cofly_holdout.local.json").read_text())
        print(
            json.dumps(
                evaluate_binary_holdout(
                    records, args.cofly, args.checkpoint, args.output, args.device or "cpu"
                ),
                indent=2,
            )
        )
