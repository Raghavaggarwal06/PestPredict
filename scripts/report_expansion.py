"""Publish frozen numerical results and local licensed image comparisons.

No raw imagery, weights, exact field locations or private collaborator artifacts
are copied to the public research directory. Test metrics never select a model.
"""

from __future__ import annotations
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pestpredict.metrics import summarize
from pestpredict.expansion_training import locked_comparison_choice

PUBLIC = Path("research/expansion")
NAMES = {
    "A0_original": "Original U-Net",
    "A": "Existing WG-only U-Net",
    "A2_previous_combined": "Previous combined C2",
    "B": "New mixture U-Net",
    "C": "ResNet18 U-Net",
    "D": "ResNet18 + augmentation",
}
ORDER = list(NAMES)


def pct(x):
    return "N/A" if x is None else f"{100 * x:.2f}"


def read(path):
    return json.loads(Path(path).read_text())


def table_row(name, field, m):
    sem = m.get("semantic", {})
    ious = sem.get("per_class_iou", {})
    return (
        f"| {NAMES[name]} | {field} | "
        + " | ".join(
            pct(m.get(k))
            for k in ["precision", "recall", "f1", "iou", "false_positive_rate", "false_negative_rate"]
        )
        + " | "
        + pct(ious.get("crop"))
        + " | "
        + pct(sem.get("mean_iou"))
        + " | "
        + pct(m.get("crop_to_weed_false_positive_rate"))
        + " |\n"
    )


HEADER = "| Model | Field/domain | Weed P% | R% | F1% | IoU% | FPR% | FNR% | Crop IoU% | Mean IoU% | Crop→weed FP% |\n|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n"


def plot_curves(name):
    history = read(PUBLIC / f"{name}_history.json")
    x = [r["epoch"] for r in history]
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.5))
    axes[0].plot(x, [r["train_loss"] for r in history])
    axes[0].set(ylabel="CE +0.5 weed Dice", title="Training loss")
    for field in history[0]["fields"]:
        axes[1].plot(x, [r["fields"][field]["f1"] * 100 for r in history], label=field.split("-2017")[0])
    axes[1].plot(
        x, [r["validation_score"] * 100 for r in history], color="black", label="Field macro", linewidth=2
    )
    axes[1].set(ylabel="Weed F1 (%)", title="Central1024 validation crops", ylim=(0, 100))
    axes[1].legend(fontsize=7)
    axes[2].plot(x, [r["crop_false_positive_rate"] * 100 for r in history], color="#ca6925")
    axes[2].axhline(5, linestyle="--", color="gray")
    axes[2].set(ylabel="Crop pixels flagged weed (%)", title="Validation crop harm", ylim=(0, 100))
    for ax in axes:
        ax.set_xlabel("Epoch")
        ax.grid(alpha=0.2)
    fig.suptitle(NAMES[name] + " — validation only, threshold 0.5")
    fig.tight_layout()
    fig.savefig(PUBLIC / f"{name}_curves.png", dpi=140)
    plt.close(fig)


def strata(reports):
    bins = read(PUBLIC / "stratification_plan.json")["density_bins"]
    out = {}
    for name, report in reports.items():
        groups = {}
        for row in report["scenes"]:
            fraction = row["weed_prevalence"]
            band = next(b["name"] for b in bins if b["lower"] <= fraction < b["upper"])
            key = row.get("source", "cofly") + "/" + band
            groups.setdefault(key, np.zeros((2, 2), np.int64))[:] += np.array(row["confusion_matrix"])
        out[name] = {k: summarize(m) for k, m in groups.items()}
    return out


def local_comparisons(models, chosen):
    output = Path("results/expansion_comparisons")
    output.mkdir(exist_ok=True)
    index = []
    for source in ["carrotweed", "cofly"]:
        if source == "carrotweed":
            roots = {n: Path(f"results/expansion_{n}_test_native/examples") for n in models}
        else:
            roots = {n: Path(f"results/expansion_{n}_legacy/cofly_examples") for n in models}
        common = set(p.name for p in roots["A"].glob("*.npz")) & set(
            p.name for p in roots[chosen].glob("*.npz")
        )
        for filename in sorted(common):
            with np.load(roots["A"] / filename) as z:
                x, y, a = z["rgb"], z["target"], z["probability"]
            with np.load(roots[chosen] / filename) as z:
                b = z["probability"]
            valid = y != 255
            truth = y == 2
            pred = b[2] >= 0.5
            palette = np.array([[75, 75, 75], [60, 160, 80], [210, 65, 55]], np.uint8)
            ground = palette[np.minimum(y, 2)]
            ground[~valid] = 0
            if source == "cofly":
                ground[y == 0] = [90, 90, 90]
            a_labels = np.nan_to_num(a[:2], nan=-1).argmax(0)
            b_labels = np.nan_to_num(b[:2], nan=-1).argmax(0)
            a_labels[a[2] >= 0.5] = 2
            b_labels[b[2] >= 0.5] = 2
            aa, bb = palette[a_labels], palette[b_labels]
            fp = np.zeros((*y.shape, 3), np.uint8)
            fn = fp.copy()
            fp[(~truth) & pred & valid] = [245, 145, 40]
            fn[truth & (~pred) & valid] = [60, 115, 245]
            panels = [x.transpose(1, 2, 0), ground, aa, bb, fp, fn]
            titles = [
                "Original RGB",
                "Reference: red=weed\n" + ("gray=nonweed" if source == "cofly" else "green=crop, gray=soil"),
                "Existing WG-only A",
                NAMES[chosen],
                "False positives (orange)",
                "False negatives (blue)",
            ]
            fig, axes = plt.subplots(1, 6, figsize=(20, 3.8))
            for ax, img, title in zip(axes, panels, titles):
                ax.imshow(np.clip(img, 0, 1) if img.dtype.kind == "f" else img)
                ax.set_title(title, fontsize=9)
                ax.axis("off")
            fig.suptitle(
                source
                + " / "
                + Path(filename).stem
                + " — fixed filename-order examples; uncalibrated predictions",
                fontsize=11,
            )
            fig.tight_layout()
            dest = output / (Path(filename).stem + ".png")
            fig.savefig(dest, dpi=170)
            plt.close(fig)
            index.append(
                {
                    "source": source,
                    "image_id": Path(filename).stem,
                    "comparison_path": str(dest),
                    "baseline": "A",
                    "new_model": chosen,
                    "selection": "First/middle/last filename-order image;not picked by prediction quality",
                    "publicly_redistributed": False,
                }
            )
    (PUBLIC / "local_example_index.json").write_text(json.dumps(index, indent=2))
    return index


def main():
    lock = read(PUBLIC / "locked_models.json")
    models = dict(lock["models"])
    models.update(read(PUBLIC / "additional_locked_models.json")["models"])
    names = [n for n in ORDER if n in models]
    data = {}
    for n in names:
        data[n] = {
            "validation": read(PUBLIC / f"{n}_val_native.json"),
            "fresh_test": read(PUBLIC / f"{n}_test_native.json"),
            "cofly": read(PUBLIC / f"{n}_cofly_legacy.json"),
            "weedsgalore": read(PUBLIC / f"{n}_weedsgalore_legacy.json"),
        }
        for report in data[n].values():
            if report["checkpoint_sha256"] != models[n]["sha256"]:
                raise ValueError("Result/checkpoint hash mismatch")
    chosen = locked_comparison_choice(lock, names)
    numerical = {
        "selection": lock,
        "additional_models": read(PUBLIC / "additional_locked_models.json"),
        "models": data,
        "research_model_for_visuals": chosen,
        "selection_basis": "Preregistered central validation selection with crop-harm constraint; if no eligible candidate, descriptive highest new validation F1. Never selected on test;not deployment approval.",
    }
    (PUBLIC / "benchmark_summary.json").write_text(json.dumps(numerical, indent=2))
    strat = {
        "fresh_test": strata({n: data[n]["fresh_test"] for n in names}),
        "legacy_cofly": strata({n: data[n]["cofly"] for n in names}),
        "caution": "Within-image density strata are descriptive,not independent field replicates or causal sensor/GSD/crop effects.",
    }
    (PUBLIC / "density_strata.json").write_text(json.dumps(strat, indent=2))
    for n in ["B", "C", "D"]:
        if n in names:
            plot_curves(n)
    fig, axes = plt.subplots(1, 4, figsize=(16, 4))
    metrics = [
        (
            "Legacy WG spatial holdout",
            lambda n: data[n]["weedsgalore"]["by_source"]["weedsgalore"]["binary"]["f1"],
        ),
        (
            "LCAS full validation\n2 ground fields; post-lock",
            lambda n: data[n]["validation"]["macro_field_weed_f1"],
        ),
        (
            "Fresh Carrot-Weed test\n1 ground collection",
            lambda n: data[n]["fresh_test"]["macro_field_weed_f1"],
        ),
        ("Legacy CoFly diagnostic\n1 aerial field; binary", lambda n: data[n]["cofly"]["binary"]["f1"]),
    ]
    for ax, (title, metric) in zip(axes, metrics):
        values = [100 * metric(n) for n in names]
        bars = ax.bar(
            range(len(names)),
            values,
            color=["#8b96a0", "#526678", "#788e77", "#d5a052", "#427ab0", "#2a8d78"][: len(names)],
        )
        short_names = {
            "A0_original": "Original",
            "A": "WG-only",
            "A2_previous_combined": "Prior mix",
            "B": "New mix",
            "C": "Pretrained",
            "D": "+ augmentation",
        }
        ax.set_xticks(range(len(names)), [short_names[n] for n in names], rotation=35, fontsize=8)
        for bar, value in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, value + 0.8, f"{value:.1f}", ha="center", fontsize=7)
        ax.set(title=title, ylim=(0, 100), ylabel="Weed F1 (%)")
        ax.grid(axis="y", alpha=0.2)
    fig.suptitle(
        "Fixed 0.5 threshold; no overall-pixel-accuracy claim; domains have different labels/coverage",
        fontsize=11,
    )
    fig.tight_layout()
    fig.savefig(PUBLIC / "field_benchmarks.png", dpi=150)
    plt.close(fig)
    examples = local_comparisons(models, chosen)
    benchmarks = (
        """# Model benchmarks — December 13, 2026

All values below are **measured**, with weed softmax threshold 0.5, native 256 px windows, 64 px overlap and Hanning probability blending. Three-class IoU uses argmax separately. FPR is FP/(TN+FP); FNR is FN/(TP+FN); crop→weed FP is threshold-positive pixels among reference crop pixels. No background-dominated overall accuracy is reported. Undefined or unavailable metrics are N/A.

[Complete numerical evidence](../research/expansion/benchmark_summary.json) · [Model/data locks](../research/expansion/locked_models.json) · [Extra frozen comparators](../research/expansion/additional_locked_models.json) · [Dataset roles](DATASET_SELECTION_STRATEGY.md).

A0 is the original bundled model; A is the previous improved WG-only U-Net; A2 is the previous combined C2. B/C/D are this study's new runs. These labels differ from the older December 9 experiment letters; see the model names. The old reported benchmark files are unchanged. A's CPU replay exactly matched the old confusion matrix; contemporaneous comparisons here use shared MPS batch 8 inference, so tiny numerical differences from the historical CPU batch 1 report are possible.

![Field comparisons; numerical results only](../research/expansion/field_benchmarks.png)

## Fresh independent ground-camera test

All 39 Carrot-Weed images are held out as one conservative collection/field component. It is not an aerial or Indiana test. Percentages:

"""
        + HEADER
    )
    for n in names:
        for field, m in data[n]["fresh_test"]["fields"].items():
            benchmarks += table_row(n, field, m)
    benchmarks += (
        """
## Independent validation fields — full native images after selection

These 40 full images were evaluated after the selected checkpoint hashes were locked. Epoch/candidate selection used central 1024 px crops, reported separately below. Full-image scores cannot retroactively select another model.

"""
        + HEADER
    )
    for n in names:
        for field, m in data[n]["validation"]["fields"].items():
            benchmarks += table_row(n, field, m)
    benchmarks += (
        """
## Previously inspected aerial diagnostic

All 201 CoFly masks, one cotton field. Weed/nonweed only: crop and soil cannot be separated, so crop/mean IoU and crop-specific FP are unavailable. This source was unseen during training but its previous results were known; it is not a new blind test.

"""
        + HEADER
    )
    for n in names:
        benchmarks += table_row(n, "CoFly cotton (legacy)", data[n]["cofly"]["binary"])
    benchmarks += """
## Original-field spatial regression

The same 26 WeedsGalore test scenes remain excluded from training. They share a physical field and capture conditions with the training split; this measures legacy regression, not independent-field generalization.

| Model | Weed P% | R% | F1% | IoU% | Crop IoU% | Mean IoU% |
|---|---:|---:|---:|---:|---:|---:|
"""
    for n in names:
        m = data[n]["weedsgalore"]["by_source"]["weedsgalore"]
        b = m["binary"]
        s = m["semantic"]
        benchmarks += (
            "| "
            + NAMES[n]
            + " | "
            + " | ".join(pct(b[k]) for k in ["precision", "recall", "f1", "iou"])
            + " | "
            + pct(s["per_class_iou"]["crop"])
            + " | "
            + pct(s["mean_iou"])
            + " |\n"
        )
    benchmarks += """
## Locked selection and training cost

| Model | Central validation macro F1% | Central crop→weed FP% | Eligible against A crop harm? | Epochs/best | Training/validation seconds |
|---|---:|---:|---|---|---|
"""
    for n in ["A", "B", "C", "D"]:
        if n not in lock["validation"]:
            continue
        v = lock["validation"][n]
        epoch = "preserved"
        timing = "not retrained"
        if n != "A":
            r = read(PUBLIC / f"{n}_run.json")
            checkpoint = Path(r["config"]["output"]) / "best.pt"
            import torch

            best = torch.load(checkpoint, map_location="cpu", weights_only=True)["epoch"]
            epoch = f"{r['epochs_run']}/{best}"
            timing = f"{r['training_seconds']:.1f}/{r['validation_seconds']:.1f}"
        benchmarks += f"| {NAMES[n]} | {pct(v['weed_f1'])} | {pct(v['crop_fp'])} | {'reference' if n == 'A' else str(n in lock['eligible_candidates'])} | {epoch} | {timing} |\n"
    benchmarks += (
        "\nValidation-selected eligible candidate: **"
        + str(lock["validation_selected_candidate"])
        + "**. No final-test score influenced this choice. Research model for image comparisons under the validation rule: **"
        + chosen
        + "**; this does not make it operationally eligible. No model is promoted.\n\n[Generalization, density strata and limitations](GENERALIZATION_EVALUATION.md) · [Training recipes, run histories and reproduction](MULTI_SOURCE_TRAINING.md) · [Deployment decision](MODEL_DEPLOYMENT_DECISION.md).\n"
    )
    benchmarks += "\n## Local runtime and memory\n\nApple M3 Pro 18 GiB, float32 MPS, seed 42; paid compute $0. Peak RSS is the cumulative process high-water mark; MPS driver memory is a sample at run end, not a continuous peak or a Render guarantee. Wall time includes checkpoint/report overhead.\n\n| Run | Parameters | Wall seconds | Peak RSS MiB | MPS driver sample MiB |\n|---|---:|---:|---:|---:|\n"
    for n in ["B", "C", "D"]:
        if n not in models:
            continue
        run = read(PUBLIC / f"{n}_run.json")
        benchmarks += f"| {NAMES[n]} | {run['parameters']:,} | {run['seconds']:.1f} | {run['peak_rss_bytes'] / 1024**2:.1f} | {(run['mps_driver_allocated_bytes'] or 0) / 1024**2:.1f} |\n"
    benchmarks += "\n[Acquisition timing](../research/expansion/acquisition/phenobench.json) distinguishes the initial approximately 711-second archive transfer from cached verification/extraction. [Preparation timing](../research/expansion/preparation_timing.json) is approximately 179 seconds derived from artifact timestamps; it is not a separately instrumented measurement. No paid or external compute was used.\n"
    Path("docs/MODEL_BENCHMARKS.md").write_text(benchmarks)
    fresh_a = data["A"]["fresh_test"]["macro_field_weed_f1"]
    fresh_new = data[chosen]["fresh_test"]["macro_field_weed_f1"]
    cofly_a = data["A"]["cofly"]["binary"]["f1"]
    cofly_new = data[chosen]["cofly"]["binary"]["f1"]
    selected_fresh = next(iter(data[chosen]["fresh_test"]["fields"].values()))
    worst_domain, worst_score = min(
        [("fresh Carrot-Weed ground collection", fresh_new), ("legacy CoFly aerial diagnostic", cofly_new)],
        key=lambda item: item[1],
    )
    evaluation = f"""# Generalization evaluation — December 13, 2026

The preregistered **validation** rule selected {NAMES[chosen]} for research comparisons, with crop harm considered before test results. This is not an operational deployment approval. On the fresh Carrot-Weed ground collection, weed F1 is **{pct(fresh_new)}%**, versus **{pct(fresh_a)}%** for the existing WG-only model ({100 * (fresh_new - fresh_a):+.2f} percentage points). On the previously inspected CoFly aerial diagnostic it is **{pct(cofly_new)}%**, versus **{pct(cofly_a)}%** ({100 * (cofly_new - cofly_a):+.2f} points). These results do not establish Indiana corn/soybean accuracy or broad aerial generalization.

[All models, including failed runs and crop harm](MODEL_BENCHMARKS.md) · [Complete scene/field confusion counts](../research/expansion/benchmark_summary.json) · [Density strata](../research/expansion/density_strata.json).

**Fresh-test conclusion:** all new models underperform the existing WG-only model on Carrot-Weed. The selected research model has only {pct(selected_fresh["recall"])}% weed recall there; lower crop false positives do not compensate for missing almost all reference weeds. The weakest listed external domain for that model is the {worst_domain}, weed F1 **{pct(worst_score)}%**. Fresh and legacy roles remain separate.

The central-crop validation filter also did not establish whole-image crop safety. Full native LCAS images show higher crop→weed FP for the selected model than for A, despite the tiny relative central-crop pass. This is a limitation of the validation sampling/selection rule, not a reason to reselect a checkpoint after looking at tests. The larger F1-selected C model was already excluded by crop harm before testing.

## What is independent

New training has two conservative independent site groups: Potsdam and a combined Bonn component. There are three acquisition source campaigns, but PhenoBench/WeedMap exact historical plot independence is unresolved. LCAS carrot and onion fields are separate from every training pixel and from each other. The entire Macedonian Carrot-Weed collection is a fresh test component; all 39 correlated frames stay together. CoFly is a legacy aerial diagnostic whose prior transfer failures were known before this study. The original WeedsGalore spatial test remains a within-training-field regression set.

There is **no fresh independently labeled aerial test field** in this executed comparison, and no labeled Indiana test. The intended Vietnamese rice binary test was inaccessible through normal official download routes. No hidden PhenoBench test labels or random within-field validation split were substituted. PhenoBench's public validation/test images were not used.

## Fixed test protocol and uncertainty

Checkpoint selection uses only the central 1024 px LCAS validation crops at threshold 0.5. The one permitted augmentation follow-up is triggered only by that validation. Model hashes are locked before fresh test predictions. Complete native test images use 256 px/64 px Hanning blending and every annotation-valid image pixel is counted once. Correlated image views can repeat physical ground; totals are image pixels, not unique area or independent farms. Three-class argmax metrics and binary weed-threshold metrics are separate. Reference crop false positives are reported wherever actual crop pixels exist; CoFly has no crop/soil separation.

The fixed test collection cannot be reused as a blind model-selection set after seeing these results. One training seed, two validation fields and one fresh ground test component do not support a reliable field-bootstrap confidence interval. None is manufactured from millions of pixels or overlapping frames. Per-field results and the weakest field are retained rather than hidden in a source-size-weighted pooled score.

## Conditions and stratification

Density bins were recorded before new test predictions: under 2%,2–10%,at least 10% reference weed pixels per source image. Confusion counts are aggregated within source/bin; these are descriptive subsets, not farm replicates. Crop, acquisition mode, sensor and geography are almost completely confounded with source. LCAS uses approximately 0.4 mm/px ground RGB; the fresh phone and CoFly distributed-image GSDs are unverified. Training GSDs range from approximately 1 mm PhenoBench through 2.5 mm WG to 9.4–10.7 mm WeedMap, but there are no independent aerial holdouts across those GSDs. No causal GSD improvement curve, growth-stage accuracy, weed-species score or soil/weather breakdown is invented without reference metadata.

## Domain-shift diagnosis

The exact CPU replay reproduces the previous WG-only confusion matrix. Verified adapters prevent label inversions: Carrot-Weed 1/2 differs from our schema, LCAS uses red crop/blue weed, PhenoBench partial plants are ignored, and CoFly nonweed is not labeled soil. CWFID's red/NIR/red channel repetition was checked on all 60 images and excluded from RGB. WeedMap's coverage/index bugs were already corrected in the prior audited loader.

A controlled test on one fixed legacy validation scene per acquisition date changes only quantization: the same normalized physical RGB is retained, then rounded to 8-bit and divided by 255. Weed F1 changes from 81.6705% to 81.6467%, a **−0.0238 percentage-point** change. This narrowly tests storage quantization; it does not test actual sensor spectral response, mosaic radiometry, crop morphology, GSD, lighting or soil. Training-only valid-pixel RGB statistics are recorded without fitting any test normalization. Suspected crop/species/stage/sensor/resolution/lighting/geography effects remain confounded; these experiments do not isolate them causally. D tests a bundled augmentation recipe and cannot identify which transform caused a change.

## Visual evidence

Six fixed filename-order comparisons are saved locally under `results/expansion_comparisons/`: three fresh Carrot-Weed images and three legacy CoFly images. Each shows original RGB, source reference, existing WG-only prediction, the validation-selected research model, false positives and false negatives. Predictions remain unverified except against the stated source reference masks; probabilities are not calibrated agronomic confidence. The [local example index](../research/expansion/local_example_index.json) contains no images or coordinates. Noncommercial source images and derived comparisons are not published in Git; only numerical charts are public.

In the fixed `carrotweed_IMG_3457` example, D labels several reference weed plants as crop, while A also flags many soil pixels. In `cofly_ID_00187`, both models flag row-aligned vegetation and miss the annotated inter-row weed region. These are observed class confusions in selected reference examples, not a causal proof of crop, sensor or resolution shift. CoFly lacks a crop mask, so no crop-specific error rate is inferred from its row pattern.

## Interpretation and next evidence

The measured changes are exploratory transfer evidence in these exact domains, not universal weed detection or an autonomous treatment validation. A model can improve weed F1 and still damage crops through false positives; the independent validation crop-harm filter and deployment gate remain explicit. Failure of a small-budget one-seed experiment does not prove that a dataset or architecture cannot help with a stronger protocol.

Highest-value next experiment: obtain confirmed permissions and blinded expert crop/weed/soil/uncertain labels for the 25 private corn regions, while keeping that entire field out of adaptation. Acquire additional independent Indiana corn and soybean fields for training, validation and final testing before further tuning. Do not turn row patterns, green vegetation or model predictions into ground truth. Use at least three untouched aerial test fields before revisiting the operational gate. [Deployment decision](MODEL_DEPLOYMENT_DECISION.md).
"""
    Path("docs/GENERALIZATION_EVALUATION.md").write_text(evaluation)
    decision = """# Model deployment decision — December 13, 2026

**Keep the original bundled model and current application default unchanged. No new model is deployed or offered as a production option.**

The preregistered gate requires at least three fresh independent aerial test fields, minimum field weed F1≥70%, recall≥80%, crop→weed FP ≤5%, clear data/model rights, and resource/end-to-end checks. This study has one fresh ground-camera test component and a previously inspected aerial diagnostic. Therefore it cannot pass the operational aerial-validation requirement, regardless of an attractive within-field or ground-camera score.

Additional restrictions: PhenoBench archive/current-site license notices conflict (NC-SA versusSA); WeedMap's commercial data/model scope remains unresolved; LCAS/Carrot-Weed restrict commercial use; encoder pretraining rights require review; the project's original code/weight license is still undecided. New checkpoints remain ignored local research artifacts. The larger ResNet18 U-Net is approximately 50 MB float32 and its measured Mac memory is not a Render 512 MB guarantee.

[Measured results, all failures and crop harm](MODEL_BENCHMARKS.md) · [Generalization interpretation](GENERALIZATION_EVALUATION.md) · [Frozen protocol](../research/expansion/protocol.json) · [Validation selection and hashes](../research/expansion/locked_models.json).

The application loader, default bundled checkpoint, local model menu, candidate-zone processing, saved private demo and Render configuration are unchanged. Public baseline inference/GIS and hosted UI smoke tests pass. The research loader handles the new architecture and explicit normalization/checkpoint fingerprints separately; it is not wired into production merely because it loads correctly. No new model's GIS export or public resource compatibility is represented as an operational validation. Historical benchmark metrics are immutable.

Before promotion: obtain compatible commercial/data/model permissions, several genuinely untouched aerial corn/soybean field tests, acceptable worst-field recall/crop harm, probability/calibration assessment, a fingerprinted end-to-end georeferenced probability/mask/GeoJSON test, and Linux/target-device memory/latency validation. Any public deployment is a separate explicit action. All outputs remain decision-support research predictions; operator review is required before spraying, and no executable spray prescription is produced here.
"""
    Path("docs/MODEL_DEPLOYMENT_DECISION.md").write_text(decision)
    summary = {
        "models": names,
        "validation_selected_research_candidate": chosen,
        "fresh_ground_f1_delta_pp": 100 * (fresh_new - fresh_a),
        "legacy_aerial_f1_delta_pp": 100 * (cofly_new - cofly_a),
        "deployment_promoted": False,
        "fresh_aerial_fields": 0,
        "fresh_ground_test_components": 1,
        "independent_validation_fields": 2,
        "independent_training_site_groups": 2,
        "training_images": 961,
        "training_patches": 7699,
        "paid_compute_usd": 0,
        "local_comparisons": len(examples),
    }
    (PUBLIC / "final_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
