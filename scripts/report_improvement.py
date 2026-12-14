"""Publish numerical evidence only; split per-scene JSON without exposing imagery."""

from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from pestpredict.metrics import summarize

ROOT = Path("research/improvement")
NAMES = ["A_native", "A", "S256", "S512", "T256", "T512"]


def load(path):
    return json.loads(Path(path).read_text())


def save(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, allow_nan=False))


def scenes(result):
    return result.get("scenes") if "scenes" in result else load(result["scene_metrics_file"])


def compact(result, filename):
    if "scenes" in result:
        dest = ROOT / "metrics" / filename
        dest.parent.mkdir(exist_ok=True)
        rows = result.pop("scenes")
        # Valid JSON array, one complete scene per line for reviewable numeric evidence.
        dest.write_text(
            "[\n"
            + ",\n".join(
                json.dumps(row, separators=(",", ":"), ensure_ascii=False, allow_nan=False) for row in rows
            )
            + "\n]\n"
        )
        result["scene_metrics_file"] = str(dest)


def strata(result):
    groups = {}
    for row in scenes(result):
        keys = [("source", row["source"])]
        if row.get("date"):
            keys.append(("source_date", row["source"] + "/" + row["date"]))
        if row.get("crop_present") is not None:
            keys.append(("source_labeled_crop_present", row["source"] + "/" + str(row["crop_present"])))
        for dimension, key in keys:
            g = groups.setdefault(
                (dimension, key), dict(matrix=np.zeros((2, 2), np.int64), images=0, crop_fp=0)
            )
            g["matrix"] += np.asarray(row["confusion_matrix"])
            g["images"] += 1
            g["crop_fp"] += row["crop_pixels_predicted_weed"]
    return [
        dict(
            dimension=dim,
            key=key,
            images=g["images"],
            crop_pixels_predicted_weed=g["crop_fp"],
            **summarize(g["matrix"]),
        )
        for (dim, key), g in groups.items()
    ]


def pct(v):
    return "N/A" if v is None else f"{100 * v:.2f}"


def main():
    lock = load(ROOT / "locked_models.json")
    tests = load(ROOT / "test_comparison.json")
    validation = load(ROOT / "validation_comparison.json")
    validation.setdefault("A_native", {"native": validation["A"]["native"]})
    ensembles = load(ROOT / "ensemble_test_comparison.json")
    aerial = load(ROOT / "weedmap_test_comparison.json")
    runs = load(ROOT / "runs.json")
    summary = dict(
        protocol_sha256=lock["protocol_sha256"],
        manifest_sha256=lock["manifest_sha256"],
        corn_choice=lock["corn_choice"],
        transfer_choice=lock["transfer_choice"],
        models={},
        threshold=0.5,
        scope="WG/CoFly/WeedMap retrospective diagnostics;WE3DS2021 reserved acquisition site on same farm,ground camera;no independent Indiana accuracy",
    )
    for name in NAMES:
        sources = dict(tests[name]["by_source"])
        sources.update(aerial["models"]["A" if name == "A_native" else name]["by_source"])
        summary["models"][name] = dict(
            sources=sources,
            policy=lock["models"][name]["policy"],
            native_aerial_policy="native",
            checkpoint_sha256=lock["models"][name]["sha256"],
            patch_size=lock["models"][name]["patch_size"],
            validation_status=lock["validation_status"][name][lock["models"][name]["policy"]],
        )
    if (ROOT / "prior_model_test.json").exists():
        prior = load(ROOT / "prior_model_test.json")
        summary["prior_model_control"] = {
            "name": "Prior multi-source D",
            "policy": prior["policy"],
            "by_source": prior["by_source"],
            "checkpoint_sha256": prior["checkpoint_sha256"],
        }
    if (ROOT / "prior_model_test_native.json").exists():
        prior_native = load(ROOT / "prior_model_test_native.json")
        summary["prior_native_control"] = {
            "name": "Prior multi-source D native",
            "policy": "native",
            "by_source": prior_native["by_source"],
            "checkpoint_sha256": prior_native["checkpoint_sha256"],
        }
    if (ROOT / "weedmap_locked_policy_replay.json").exists():
        replay = load(ROOT / "weedmap_locked_policy_replay.json")
        summary["posthoc_locked_policy_replay"] = {
            "by_source": replay["by_source"],
            "plan": replay["plan"],
            "seconds": replay["seconds"],
        }
    save(ROOT / "summary.json", summary)
    save(ROOT / "test_strata.json", {name: strata(r) for name, r in tests.items()})
    for name in ["S256", "S512", "T256", "T512"]:
        save(ROOT / f"history_{name}.json", load(f"results/improvement_{name}/history.json"))
    lines = [
        "# Measured follow-up results — December 13, 2026",
        "",
        f"Validation-selected corn specialist: **{lock['corn_choice']}**. Validation-selected transfer diagnostic: **{lock['transfer_choice']}**. Selection eligibility is recorded below; a selected ineligible diagnostic is not a promotion recommendation.",
        "",
        "The original reported benchmark and bundled model are unchanged. Every number below uses published expert masks and threshold 0.5. This is present-image segmentation, not a future-weed forecast.",
        "",
        "| Model | Policy | WG F1 / IoU | CoFly F1 / IoU | WE3DS2021 F1 / IoU | WeedMap F1 / IoU |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for name in NAMES:
        m = summary["models"][name]
        values = []
        for source in ["weedsgalore", "cofly", "we3ds", "weedmap"]:
            s = m["sources"][source]
            values.append(pct(s["f1"]) + " / " + pct(s["iou"]))
        lines.append("| " + name + " | " + m["policy"] + " | " + " | ".join(values) + " |")
    lines += [
        "",
        "Scores are percentages. WeedMap uses the predeclared native policy for all models; other columns use each model’s validation-locked policy. A is the existing WG-only research baseline, not the older bundled checkpoint. S models use WG labels only; T models use six verified label sources. Native expert grids and pixel coverage are unchanged across methods.",
        "",
        "**Test scope:** WG 26 and CoFly 36 are retrospective within-field spatial holdouts. WeedMap 557 images come from one previously researched aerial sugar-beet field component; none of the A/S/T checkpoints trained on WeedMap images, but possible site overlap with PhenoBench training prevents an independent-site claim for T. WE3DS 256 is the reserved 2021 acquisition site, separated from 2020 training/validation but on the same experimental farm and photographed from the ground. None establishes Indiana aerial performance. Carrot-Weed and LCAS carrots are now training data and supply no new held-out metrics.",
        "",
        "| Model | Validation eligibility | Reasons |",
        "|---|---|---|",
    ]
    for name in NAMES:
        s = summary["models"][name]["validation_status"]
        if name in ("A", "A_native"):
            lines.append(
                "| "
                + name
                + " | Control | Existing model reference; candidate constraints compare to A_native |"
            )
            continue
        lines.append(
            "| "
            + name
            + " | "
            + str(s["eligible"])
            + " | "
            + ("; ".join(s["failures"]) or "All intended source constraints pass")
            + " |"
        )
    if "prior_model_control" in summary:
        lines += [
            "",
            "## Previous multi-source model controls",
            "",
            "Prior D is the earlier validation-selected ResNet18 model trained on WG, WeedMap and PhenoBench. Both unchanged native inference and its new globally validation-selected inference policy were fixed before new-site testing. Global policy selection trades performance between sources; both are reported. WeedMap cannot test this model because it trained on those images.",
            "",
            "| Control | Source | F1 / IoU | Recall | Crop→weed FP |",
            "|---|---|---:|---:|---:|",
        ]
        for control in ["prior_native_control", "prior_model_control"]:
            if control not in summary:
                continue
            for source, m in summary[control]["by_source"].items():
                lines.append(
                    "| "
                    + summary[control]["name"]
                    + " | "
                    + source
                    + " | "
                    + pct(m["f1"])
                    + " / "
                    + pct(m["iou"])
                    + " | "
                    + pct(m["recall"])
                    + " | "
                    + pct(m["crop_to_weed_false_positive_rate"])
                    + " |"
                )
    lines += [
        "",
        "## Fixed corn ensembles",
        "",
        "Both methods average A and one specialist with weights 0.5/0.5 on the native pixel grid. Weights and threshold were fixed before testing; eligibility and choice use corn validation only. They have no fresh-site or independent-field performance claim.",
        "",
        "| Ensemble | Validation F1 | Test precision | Test recall | Test F1 | Test IoU | Crop→weed FP |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    enslock = load(ROOT / "ensemble_lock.json")
    for name, r in ensembles.items():
        m = r["by_source"]["weedsgalore"]
        v = enslock["validation"][name]["by_source"]["weedsgalore"]
        lines.append(
            "| "
            + name
            + " | "
            + pct(v["f1"])
            + " | "
            + " | ".join(
                pct(m[k]) for k in ["precision", "recall", "f1", "iou", "crop_to_weed_false_positive_rate"]
            )
            + " |"
        )
    lines += [
        "",
        f"Corn ensemble selected by validation: **{enslock['selected']}**, eligibility **{enslock['status'][enslock['selected']]['eligible']}**.",
        "",
        "## Pixel errors and crop harm",
        "",
        "| Model | Source | FP pixels | FN pixels | Recall | Crop→weed FP |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for name, m in summary["models"].items():
        for source, s in m["sources"].items():
            c = s["confusion_matrix"]
            lines.append(
                "| "
                + name
                + " | "
                + source
                + " | "
                + f"{c[0][1]:,}"
                + " | "
                + f"{c[1][0]:,}"
                + " | "
                + pct(s["recall"])
                + " | "
                + pct(s["crop_to_weed_false_positive_rate"])
                + " |"
            )
    lines += [
        "",
        "CoFly negatives combine cotton and soil, so crop harm is **N/A**, not zero. Its nonweed FPR is available in the machine-readable metrics. False positives/negatives are pixel counts, not individual plants. Per-date and labeled-crop-presence strata are in `research/improvement/test_strata.json`; images without separable crop labels are excluded from crop-presence strata.",
        "",
        "## Resources and reproduction",
        "",
        "| Run | Epochs | Training seconds | Validation seconds | Total seconds | Process peak RSS GiB |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, r in runs.items():
        lines.append(
            f"| {name} | {r['epochs_run']} | {r['training_seconds']:.1f} | {r['validation_seconds']:.1f} | {r['seconds']:.1f} | {r['peak_rss_bytes'] / 1024**3:.2f} |"
        )
    total = sum(r["seconds"] for r in runs.values())
    lines += [
        "",
        f"The four model runs totaled {total / 60:.1f} minutes on the local Mac M3 Pro/MPS, with no paid compute. Runtime excludes download, final comparison and private previews. RSS is the process high-water mark and can include preceding runs in that process; ending MPS driver allocation is not peak GPU memory. Checkpoint hashes, source roles, train/validation IDs, loss weights, environment and full histories are saved as numerical artifacts. Weights remain ignored locally.",
        "",
        "[Method, sources, limitations and exact commands](EXISTING_LABEL_IMPROVEMENT.md). [Numeric summary](../research/improvement/summary.json). [Comparison plot](../research/improvement/comparison.png).",
        "",
        "No new model is automatically deployed. Rights and independent aerial safety/performance requirements remain unresolved. A same-farm ground-site improvement or within-field corn improvement must not be advertised as verified weed detection on Dhyan’s unlabeled field.",
    ]
    if "posthoc_locked_policy_replay" in summary:
        replay = summary["posthoc_locked_policy_replay"]
        m = replay["by_source"]["weedmap"]
        lines += [
            "",
            "## Post-hoc check of the already-locked aerial preprocessing",
            "",
            "The preregistered WeedMap comparison above deliberately used native input for every model. After observing that failure, this additional compatibility check applies T256's already-locked GSD policy to all 557 images. Source nominal GSD is 9.4–10.7 mm/pixel; the frozen rule upsamples to nominal 2.5 mm/pixel and restores probabilities to the unchanged native expert grid. No model, threshold, scale factor, selection rule or primary test result changes.",
            "",
            "This is **post hoc**, prompted by the native failure: it is not a new blind test or a basis for model selection. Possible PhenoBench training-site overlap also remains. The native failure is retained in the table and figure.",
            "",
            f"T256 native F1 **{pct(summary['models']['T256']['sources']['weedmap']['f1'])}%**; locked-policy replay F1 **{pct(m['f1'])}%**, IoU **{pct(m['iou'])}%**, recall **{pct(m['recall'])}%**, crop→weed FP **{pct(m['crop_to_weed_false_positive_rate'])}%**. Existing native reference A is **{pct(summary['models']['A']['sources']['weedmap']['f1'])}% F1**.",
            "",
            "[Replay plan](../research/improvement/weedmap_locked_policy_replay_plan.json) and [complete numerical evidence](../research/improvement/weedmap_locked_policy_replay.json) are separate from the preregistered comparison.",
        ]
    Path("docs/EXISTING_LABEL_RESULTS.md").write_text("\n".join(lines) + "\n")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(12, 8), sharey=True)
    for ax, (source, title) in zip(
        axes.flat,
        [
            ("weedsgalore", "Corn: retrospective spatial holdout"),
            ("cofly", "Cotton: retrospective spatial holdout"),
            ("we3ds", "Reserved 2021 site: ground camera, same farm"),
            ("weedmap", "Aerial sugar beet: retrospective collection holdout"),
        ],
    ):
        display_names = NAMES + (["E256", "E512"] if source == "weedsgalore" else [])
        values = [summary["models"][n]["sources"][source]["f1"] * 100 for n in NAMES]
        if source == "weedsgalore":
            values += [ensembles[n]["by_source"][source]["f1"] * 100 for n in ["E256", "E512"]]
        bars = ax.bar(
            display_names,
            values,
            color=["#42516b", "#8593a8", "#32956b", "#75b798", "#ca9238", "#e1ba6c", "#7963a8", "#aa8fc9"][
                : len(display_names)
            ],
        )
        ax.tick_params(axis="x", labelsize=8)
        ax.bar_label(bars, fmt="%.1f", padding=3, fontsize=9)
        ax.set_ylim(0, 100)
        ax.set_title(title, fontsize=11)
        ax.set_ylabel("Weed F1 (%)")
        ax.grid(axis="y", alpha=0.2)
        ax.set_axisbelow(True)
    fig.suptitle("Existing published labels: fixed-threshold follow-up", fontsize=15)
    fig.text(
        0.5,
        0.02,
        "Threshold 0.5. Policies fixed using validation; scope differs by panel. Original benchmark unchanged.",
        ha="center",
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    fig.savefig(ROOT / "comparison.png", dpi=160)
    plt.close(fig)
    # Full per-scene evidence stays public in small files; no file exceeds the asset budget.
    for name, policies in validation.items():
        for policy, result in policies.items():
            compact(result, f"validation_{name}_{policy}.json")
    for name, result in tests.items():
        compact(result, f"test_{name}.json")
    for name, result in aerial["models"].items():
        compact(result, f"aerial_{name}.json")
    if (ROOT / "prior_model_test.json").exists():
        prior = load(ROOT / "prior_model_test.json")
        compact(prior, "test_prior_D.json")
        save(ROOT / "prior_model_test.json", prior)
    if (ROOT / "prior_model_test_native.json").exists():
        prior_native = load(ROOT / "prior_model_test_native.json")
        compact(prior_native, "test_prior_D_native.json")
        save(ROOT / "prior_model_test_native.json", prior_native)
    if (ROOT / "weedmap_locked_policy_replay.json").exists():
        replay = load(ROOT / "weedmap_locked_policy_replay.json")
        compact(replay, "posthoc_weedmap_T256.json")
        save(ROOT / "weedmap_locked_policy_replay.json", replay)
    save(ROOT / "validation_comparison.json", validation)
    save(ROOT / "test_comparison.json", tests)
    save(ROOT / "weedmap_test_comparison.json", aerial)
    print("Saved results, numerical figure and per-scene evidence. Four-run minutes:", round(total / 60, 1))


if __name__ == "__main__":
    main()
