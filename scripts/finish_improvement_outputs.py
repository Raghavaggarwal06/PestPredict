"""Sequence the fixed extra tests and local previews after all training/main tests finish."""

import json
import subprocess
import sys
import time
from pathlib import Path
from pestpredict.multidata import fingerprint


def main():
    root = Path("research/improvement")
    state = Path("results/improvement_pipeline_state.json")

    def status(step):
        state.write_text(json.dumps(dict(step=step, unix_time=time.time()), indent=2))
        print(step, flush=True)

    status("Waiting for four training runs and main locked tests")
    while not (root / "runs.json").exists():
        log = Path("results/improvement_followup.log")
        if log.exists() and "Traceback (most recent call last)" in log.read_text():
            raise RuntimeError("Main experiment failed;inspect log before any output continuation")
        time.sleep(10)
    extensions = json.loads((root / "extensions_lock.json").read_text())
    for name, digest in extensions["files_sha256"].items():
        if fingerprint(root / name) != digest:
            raise ValueError("Pretest extension changed:" + name)
    tasks = [
        (
            "Aerial collection holdout",
            "weedmap_test_comparison.json",
            ["scripts/evaluate_improvement_aerial.py"],
        ),
        (
            "Prior multi-source baseline",
            "prior_model_test.json",
            ["scripts/evaluate_improvement_prior_control.py", "test"],
        ),
        (
            "Unchanged prior multi-source baseline",
            "prior_model_test_native.json",
            ["scripts/evaluate_improvement_prior_control.py", "test_native"],
        ),
    ]
    for title, artifact, cmd in tasks:
        if not (root / artifact).exists():
            status(title)
            subprocess.run([sys.executable, *cmd], check=True)
    if not Path(".private/improvement_20261213/report.json").exists():
        status("Local-only saved-crop preview;no original orthomosaic access")
        subprocess.run([sys.executable, "scripts/preview_improvement_private.py"], check=True)
    status("Numerical reports and public chart")
    subprocess.run([sys.executable, "scripts/report_improvement.py"], check=True)
    status("Complete")


if __name__ == "__main__":
    main()
