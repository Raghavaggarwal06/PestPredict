"""Evaluate locked A/B/C/C2 checkpoints, verify the baseline, and publish numeric evidence.

Execute only after all three training runs finish. No test-driven model selection.
Raw images, model weights and full probability arrays remain in ignored storage.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

from pestpredict.metrics import summarize
from pestpredict.multidata import fingerprint
from pestpredict.multitraining import evaluate_binary_holdout, evaluate_experiment

CHECKPOINTS = {
    "A": "samples/model/unet_rgb.pt",
    "B": "results/multidata_B_v1/best.pt",
    "C": "results/multidata_C_v1/best.pt",
    "C2": "results/multidata_C2_v1/best.pt",
}


def percentage(value):
    return "N/A" if value is None else f"{100 * value:.2f}"


def curves(history, output, label):
    epochs = [r["epoch"] for r in history]
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.5))
    ax[0].plot(epochs, [r["train_loss"] for r in history])
    ax[0].set(title="Training loss", xlabel="Epoch", ylabel="Weighted CE + weed Dice")
    ax[1].plot(epochs, [r["validation_score"] for r in history])
    ax[1].set(title="Held-out validation checkpoint criterion", xlabel="Epoch", ylabel="WeedsGalore weed F1")
    for a in ax:
        a.grid(alpha=0.2)
    fig.suptitle(f"{label}: validation only, threshold 0.5")
    fig.tight_layout()
    fig.savefig(output, dpi=140)
    plt.close(fig)


def report(prepared, output_root, public, execute=False):
    prepared, output_root, public = Path(prepared), Path(output_root), Path(public)
    public.mkdir(parents=True, exist_ok=True)
    roots = {"weedsgalore": "data/raw/weedsgalore-dataset", "weedmap": "data/raw/weedmap/RedEdge"}
    cofly_root = "data/raw/cofly/CoFly-WeedDB"
    records = json.loads((prepared / "cofly_holdout.local.json").read_text())
    runs = {
        role: json.loads(Path(f"results/multidata_{role}_v1/run.json").read_text())
        for role in ("B", "C", "C2")
    }
    b, c = runs["B"]["config"], runs["C"]["config"]
    if {k: v for k, v in b.items() if k != "sources"} != {k: v for k, v in c.items() if k != "sources"}:
        raise ValueError("B/C recipes differ beyond source lists")
    if runs["B"]["provenance"]["all_validation_ids"] != runs["C"]["provenance"]["all_validation_ids"]:
        raise ValueError("B/C checkpoint selection sets differ")
    if runs["B"]["provenance"]["all_validation_ids"] != runs["C2"]["provenance"]["all_validation_ids"]:
        raise ValueError("C2 checkpoint selection set differs")
    preferred = max(("C", "C2"), key=lambda role: runs[role]["best_validation_score"])
    (public / "validation_selection.json").write_text(
        json.dumps(
            {
                "combined_candidate_preferred_before_test": preferred,
                "criterion": "Same WeedsGalore validation F1 at 0.5; no external test selection",
                "validation_f1": {role: run["best_validation_score"] for role, run in runs.items()},
            },
            indent=2,
        )
    )
    locked = {role: {"path": path, "sha256": fingerprint(path)} for role, path in CHECKPOINTS.items()}
    lock_path = public / "locked_models.json"
    if lock_path.exists() and json.loads(lock_path.read_text()) != locked:
        raise ValueError("Checkpoints changed after test lock")
    lock_path.write_text(json.dumps(locked, indent=2))
    results = {}
    for role, checkpoint in CHECKPOINTS.items():
        outputs = {"weedsgalore": output_root / role / "weedsgalore", "cofly": output_root / role / "cofly"}
        results[role] = {}
        for dataset, directory in outputs.items():
            path = directory / "metrics.json"
            if not path.exists():
                if not execute:
                    raise FileNotFoundError(f"Missing evaluation {path}; pass --evaluate after training")
                if dataset == "weedsgalore":
                    result = evaluate_experiment(prepared, roots, checkpoint, directory, "cpu")
                else:
                    result = evaluate_binary_holdout(records, cofly_root, checkpoint, directory, "cpu")
            else:
                result = json.loads(path.read_text())
            if result["checkpoint_sha256"] != locked[role]["sha256"]:
                raise ValueError("Evaluation/checkpoint fingerprint mismatch")
            results[role][dataset] = result
            (public / f"{role}_{dataset}_metrics.json").write_text(json.dumps(result, indent=2))
            if role == "A" and dataset == "weedsgalore":
                actual = result["by_source"]["weedsgalore"]["binary"]
                baseline = json.loads(Path("results/test/metrics.json").read_text())["model"]
                if actual != baseline:
                    raise ValueError("Original full-test result failed exact numerical reproduction")
                print("Original benchmark reproduced exactly", flush=True)
        print(f"Completed {role}", flush=True)
    for role, run in runs.items():
        history_path = Path(f"results/multidata_{role}_v1/history.json")
        shutil.copyfile(history_path, public / f"{role}_history.json")
        (public / f"{role}_run.json").write_text(json.dumps(run, indent=2))
        curves(json.loads(history_path.read_text()), public / f"{role}_curves.png", role)
    summary = {}
    a_w = results["A"]["weedsgalore"]["by_source"]["weedsgalore"]
    a_e = results["A"]["cofly"]["binary"]
    for role in CHECKPOINTS:
        w = results[role]["weedsgalore"]["by_source"]["weedsgalore"]
        e = results[role]["cofly"]["binary"]
        pooled = summarize(np.array(w["binary"]["confusion_matrix"]) + np.array(e["confusion_matrix"]))
        deltas = {
            "weedsgalore_" + key + "_pp": (
                100 * (w["binary"][key] - a_w["binary"][key])
                if w["binary"][key] is not None and a_w["binary"][key] is not None
                else None
            )
            for key in ("precision", "recall", "f1", "iou")
        }
        deltas.update(
            {
                "cofly_" + key + "_pp": (
                    100 * (e[key] - a_e[key]) if e[key] is not None and a_e[key] is not None else None
                )
                for key in ("precision", "recall", "f1", "iou")
            }
        )
        deltas["crop_iou_pp"] = 100 * (
            w["semantic"]["per_class_iou"]["crop"] - a_w["semantic"]["per_class_iou"]["crop"]
        )
        gate = (
            deltas["weedsgalore_f1_pp"] >= 0.5
            and deltas["weedsgalore_recall_pp"] >= -1
            and deltas["crop_iou_pp"] >= -1
            and deltas["cofly_f1_pp"] >= 0.5
        )
        summary[role] = {
            "weedsgalore": w,
            "cofly_binary": e,
            "deltas_vs_A": deltas,
            "pooled_binary_pixel_weighted": pooled,
            "source_macro_weed_f1": (w["binary"]["f1"] + e["f1"]) / 2,
            "numerical_candidate_gate": gate if role != "A" else None,
            "default_promoted": False,
            "checkpoint": locked[role],
        }
    evidence = {
        "date": "2026-12-09",
        "models": summary,
        "baseline_exactly_reproduced": True,
        "combined_candidate_preferred_before_test": preferred,
        "weedmap_test": None,
        "weedmap_test_reason": "All RGB maps overlap in one training component.",
        "evaluation_hardware": "Apple M3 Pro CPU; PyTorch " + str(torch.__version__),
        "default": "Original U-Net unchanged; no Render deployment performed",
        "generalization_limits": "Only one independent cotton test field; no Indiana corn/soybean evidence. "
        "Overlapping test views are correlated; no field-level confidence interval or multi-seed inference.",
        "aggregate_limit": "CoFly dominates pooled pixels; binary aggregate cannot replace per-source metrics. "
        "CoFly crop and three-class mean IoU are undefined.",
    }
    (public / "comparison.json").write_text(json.dumps(evidence, indent=2, allow_nan=False))
    lines = [
        "# Measured model comparison",
        "",
        "Executed December 9, 2026. All percentages below are measured; "
        "differences are absolute percentage points. No new model was chosen using these test labels. "
        "[Protocol and training](MULTI_DATASET_TRAINING.md) · [Dataset audit](DATASET_INTEGRATION.md) · "
        "[Machine-readable evidence](../research/multidata/comparison.json).",
        "",
        "## Original WeedsGalore test: 26 scenes / 9,360,000 pixels",
        "",
        "| Model | Weed precision % | Recall % | F1 % | IoU % | Crop IoU % | Mean IoU % | FP pixels | FN pixels |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for role, s in summary.items():
        w, sem = s["weedsgalore"]["binary"], s["weedsgalore"]["semantic"]
        lines.append(
            f"| {role} | "
            + " | ".join(percentage(w[k]) for k in ("precision", "recall", "f1", "iou"))
            + f" | {percentage(sem['per_class_iou']['crop'])} | {percentage(sem['mean_iou'])} | "
            f"{w['confusion_matrix'][0][1]:,} | {w['confusion_matrix'][1][0]:,} |"
        )
    lines += [
        "",
        "A is the original U-Net. B is the improved recipe on WeedsGalore only. C adds WeedMap from scratch. "
        "C2 is the recorded B-initialized low-learning-rate 3:1 replay follow-up; it uses additional training compute. "
        "A's saved binary metrics/confusion counts reproduced **exactly**. Weed metrics use threshold 0.5; "
        "crop/mean IoU use three-class argmax and a separate 3×3 matrix. This remains one shared training/test physical field.",
        "",
        "## Independent CoFly cotton-field binary test",
        "",
        "All 201 expert-masked images are held out from all training and validation. This is one entirely unseen "
        "source field, not 201 independent fields. Its nonweed label contains cotton and soil; crop IoU and "
        "three-class mean IoU cannot be calculated.",
        "",
        "| Model | Weed precision % | Recall % | F1 % | IoU % | FP pixels | FN pixels |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for role, s in summary.items():
        e = s["cofly_binary"]
        lines.append(
            f"| {role} | "
            + " | ".join(percentage(e[k]) for k in ("precision", "recall", "f1", "iou"))
            + f" | {e['confusion_matrix'][0][1]:,} | {e['confusion_matrix'][1][0]:,} |"
        )
    lines += [
        "",
        "## Changes versus the original model",
        "",
        "| Model | WeedsGalore precision Δpp | Recall Δpp | F1 Δpp | IoU Δpp | CoFly F1 Δpp | CoFly IoU Δpp |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for role in ("B", "C", "C2"):
        d = summary[role]["deltas_vs_A"]
        lines.append(
            f"| {role} | "
            + " | ".join(
                f"{d[k]:+.2f}" if d[k] is not None else "N/A"
                for k in [
                    "weedsgalore_precision_pp",
                    "weedsgalore_recall_pp",
                    "weedsgalore_f1_pp",
                    "weedsgalore_iou_pp",
                    "cofly_f1_pp",
                    "cofly_iou_pp",
                ]
            )
            + " |"
        )
    lines += [
        "",
        "## Training and evaluation time",
        "",
        "| Model | Epochs run / selected | Train seconds | Validation seconds | Evaluation seconds (WG / CoFly) |",
        "|---|---:|---:|---:|---:|",
    ]
    for role in CHECKPOINTS:
        if role == "A":
            epochs, duration, validation = (
                "20 / 19 (historical)",
                "269.32 total historical epoch time",
                "included",
            )
        else:
            run = runs[role]
            epochs = f"{run['epochs_run']} / {results[role]['weedsgalore']['checkpoint_epoch']}"
            duration, validation = f"{run['training_seconds']:.2f}", f"{run['validation_seconds']:.2f}"
        lines.append(
            f"| {role} | {epochs} | {duration} | {validation} | "
            f"{results[role]['weedsgalore']['seconds']:.2f} / {results[role]['cofly']['seconds']:.2f} |"
        )
    lines += [
        "",
        "B/C/C2 trained locally on Apple M3 Pro MPS, float32, seed 42; evaluation used CPU batch 1 "
        "for all four checkpoints. No paid hardware was used. Loss/validation curves: "
        "[B](../research/multidata/B_curves.png), [C](../research/multidata/C_curves.png), "
        "[C2](../research/multidata/C2_curves.png).",
        "",
        "## Candidate gate and deployment decision",
        "",
    ]
    lines.append(
        f"Combined candidate preferred **before test evaluation** by validation F1: **{preferred}**. "
        "Both combined runs remain in the results; C2 is not a compute-matched single-factor ablation."
    )
    lines.append("")
    for role in ("B", "C", "C2"):
        lines.append(
            f"- {role}: predefined numerical gate **{'passed' if summary[role]['numerical_candidate_gate'] else 'failed'}**. "
            "Original default preserved."
        )
    lines += [
        "",
        "Gate: original-field F1 at least +0.5pp, recall at least baseline−1pp, crop IoU at least "
        "baseline−1pp, and independent CoFly F1 at least +0.5pp. Passing this numerical gate alone does not "
        "authorize a new default: regression/resource tests and data/model rights must also pass. Combined "
        "weights remain local research-only under unresolved WeedMap data-rights scope. No live Render update occurred.",
        "",
        "Sannidhi's SegFormer test score is **unverified/unavailable**: the pushed table compares validation "
        "to baseline test, and weights/training manifests/test reports were not supplied. It is excluded from "
        "rankings. This run does not prove Indiana accuracy or broad field generalization. CoFly tests cotton, "
        "uses a weed-positive annotated subset, and contains correlated overlapping views. One seed and one "
        "independent field do not establish statistical robustness. WeedMap has no suitable independent RGB "
        "test because map groups overlap; no training-set result is presented as a test score.",
        "",
        "Numerical source-macro and pixel-pooled binary aggregates, complete scene confusion counts, three-class "
        "matrices, checkpoint/config fingerprints and logs are in the linked evidence. The pixel-pooled aggregate "
        "is dominated by CoFly and cannot justify promotion. Representative original/ground-truth/A/B/C/FP/FN "
        "image comparisons stay in ignored local evaluation outputs; no raw collaborator imagery is published.",
    ]
    lines += [
        "",
        "## Interpretation and next experiment",
        "",
        f"C2 changes original-field F1 by {100 * (summary['C2']['weedsgalore']['binary']['f1'] - summary['B']['weedsgalore']['binary']['f1']):+.2f}pp "
        f"relative to B, but changes external CoFly F1 by {100 * (summary['C2']['cofly_binary']['f1'] - summary['B']['cofly_binary']['f1']):+.2f}pp. "
        "That small original-field difference is not evidence that adding WeedMap improves generalization. "
        "The replay follow-up also changes initialization, learning rate and compute, so it does not isolate a data-only effect.",
        "",
        (
            "All independent-field weed F1 scores are below 2%. No practically useful new-field performance "
            "was demonstrated; no candidate is ready for deployment."
            if max(m["cofly_binary"]["f1"] for m in summary.values()) < 0.02
            else "Independent-field scores remain source-specific and require replication before deployment."
        ),
        "",
        "Crop appearance, sensor/radiometric distribution and ground-resolution shift are plausible failure "
        "mechanisms, not isolated causal findings from this experiment. Dtype scaling alone is not sensor calibration.",
        "",
        "Highest-value next experiment: obtain permission and blinded expert soil/crop/weed/uncertain labels "
        "for the existing 25 private Indiana corn regions; hold that field out from adaptation and compare "
        "the frozen candidates once. Any subsequent fine-tuning requires different training/validation fields. "
        "Add independent soybean fields before making soybean claims. Do not tune these four models on CoFly "
        "test labels after inspecting these results.",
    ]
    Path("docs/MODEL_COMPARISON.md").write_text("\n".join(lines) + "\n")
    print(
        json.dumps(
            {
                k: {
                    "WG_F1": v["weedsgalore"]["binary"]["f1"],
                    "CoFly_F1": v["cofly_binary"]["f1"],
                    "gate": v["numerical_candidate_gate"],
                }
                for k, v in summary.items()
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", default="data/processed/multidata-v4")
    parser.add_argument("--output-root", default="results/multidata_evaluation")
    parser.add_argument("--public", default="research/multidata")
    parser.add_argument("--evaluate", action="store_true")
    args = parser.parse_args()
    report(args.prepared, args.output_root, args.public, args.evaluate)
