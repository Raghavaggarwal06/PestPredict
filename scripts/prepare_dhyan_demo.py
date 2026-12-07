"""Build a private, frozen-checkpoint demo from bounded regions, never the full field."""

import argparse
from pathlib import Path
import subprocess

from pestpredict.dhyan_demo import prepare_selection, run_predictions

REPO = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, help="Original georeferenced uint8 RGBA/RGB orthomosaic; read-only")
    p.add_argument("--private-dir", type=Path, default=REPO / ".private/dhyan_demo")
    p.add_argument("--checkpoint", type=Path, default=REPO / "results/unet_rgb/best.pt")
    p.add_argument("--stage", choices=["select", "predict", "all"], default="all")
    p.add_argument("--seed", type=int, default=20261201)
    p.add_argument("--device", choices=["auto", "cpu", "mps", "cuda"], default="auto")
    a = p.parse_args()
    destination = a.private_dir.resolve()
    if not destination.is_relative_to(REPO / ".private"):
        p.error("Private outputs must remain under the ignored repository .private/ directory")
    check = subprocess.run(["git", "check-ignore", "-q", str(destination)], cwd=REPO)
    if check.returncode != 0:
        p.error("Destination must be ignored by Git before private data can be generated")
    (REPO / ".private").mkdir(mode=0o700, exist_ok=True)
    (REPO / ".private").chmod(0o700)
    if a.stage in ("select", "all"):
        if a.input is None:
            p.error("--input is required for sampling")
        selection = prepare_selection(a.input, destination, a.seed)
        print(f"Frozen {len(selection['regions'])} regions before loading any model", flush=True)
    if a.stage in ("predict", "all"):
        result = run_predictions(destination, a.checkpoint, a.device)
        print(
            f"Saved {result['region_count']} private regions at fixed threshold {result['threshold']}",
            flush=True,
        )
