#!/usr/bin/env python3
"""Execute frozen existing-label experiments, sequentially on one local GPU."""

import argparse
import json
from pathlib import Path
from pestpredict.improvement_data import prepare_manifest
from pestpredict.improvement_training import train

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("runs", nargs="+", choices=["S256", "S512", "T256", "T512"])
    a = p.parse_args()
    for name in a.runs:
        cfg = json.loads(Path(f"configs/improvement/{name}.json").read_text())
        manifest = Path(
            "research/improvement/transfer_manifest.json"
            if name.startswith("T")
            else "research/improvement/corn_manifest.json"
        )
        if not manifest.exists():
            prepare_manifest(name.startswith("T"))
        print(json.dumps(train(cfg, manifest)), flush=True)
