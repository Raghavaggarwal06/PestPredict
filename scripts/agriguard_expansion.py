"""Execute the preregistered local expansion study; raw data/checkpoints stay ignored."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pestpredict.expansion_data import prepare_expansion
from pestpredict.expansion_training import train_expansion, evaluate_checkpoint

p = argparse.ArgumentParser(description=__doc__)
s = p.add_subparsers(dest="command", required=True)
s.add_parser("prepare")
t = s.add_parser("train")
t.add_argument("config", type=Path)
e = s.add_parser("evaluate")
e.add_argument("checkpoint", type=Path)
e.add_argument("--split", choices=["val", "test"], required=True)
e.add_argument("--output", type=Path, required=True)
e.add_argument("--central", action="store_true")
a = p.parse_args()
if a.command == "prepare":
    m = prepare_expansion()
    print("Prepared", len(m["scenes"]), "images", len(m["tiles"]), "training patches")
elif a.command == "train":
    print(json.dumps(train_expansion(json.loads(a.config.read_text())), indent=2))
else:
    r = evaluate_checkpoint(a.checkpoint, a.split, a.output, central=a.central)
    print(json.dumps({k: v for k, v in r.items() if k != "scenes"}, indent=2))
