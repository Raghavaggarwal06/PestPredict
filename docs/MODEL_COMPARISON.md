# Measured model comparison

Executed December 9, 2026. All percentages below are measured; differences are absolute percentage points. No new model was chosen using these test labels. [Protocol and training](MULTI_DATASET_TRAINING.md) · [Dataset audit](DATASET_INTEGRATION.md) · [Machine-readable evidence](../research/multidata/comparison.json).

## Original WeedsGalore test: 26 scenes / 9,360,000 pixels

| Model | Weed precision % | Recall % | F1 % | IoU % | Crop IoU % | Mean IoU % | FP pixels | FN pixels |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 76.33 | 87.58 | 81.57 | 68.87 | 56.44 | 74.25 | 135,061 | 61,763 |
| B | 81.22 | 89.92 | 85.35 | 74.45 | 65.53 | 79.28 | 103,381 | 50,106 |
| C | 77.46 | 86.55 | 81.75 | 69.14 | 58.48 | 75.23 | 125,238 | 66,856 |
| C2 | 83.43 | 87.45 | 85.39 | 74.50 | 65.83 | 79.45 | 86,391 | 62,410 |

A is the original U-Net. B is the improved recipe on WeedsGalore only. C adds WeedMap from scratch. C2 is the recorded B-initialized low-learning-rate 3:1 replay follow-up; it uses additional training compute. A's saved binary metrics/confusion counts reproduced **exactly**. Weed metrics use threshold 0.5; crop/mean IoU use three-class argmax and a separate 3×3 matrix. This remains one shared training/test physical field.

## Independent CoFly cotton-field binary test

All 201 expert-masked images are held out from all training and validation. This is one entirely unseen source field, not 201 independent fields. Its nonweed label contains cotton and soil; crop IoU and three-class mean IoU cannot be calculated.

| Model | Weed precision % | Recall % | F1 % | IoU % | FP pixels | FN pixels |
|---|---:|---:|---:|---:|---:|---:|
| A | 0.99 | 7.88 | 1.76 | 0.89 | 73,090,695 | 8,552,659 |
| B | 1.06 | 8.66 | 1.89 | 0.95 | 75,132,487 | 8,480,318 |
| C | 0.92 | 7.01 | 1.63 | 0.82 | 69,987,367 | 8,632,810 |
| C2 | 0.97 | 7.62 | 1.72 | 0.87 | 72,501,050 | 8,576,467 |

## Changes versus the original model

| Model | WeedsGalore precision Δpp | Recall Δpp | F1 Δpp | IoU Δpp | CoFly F1 Δpp | CoFly IoU Δpp |
|---|---:|---:|---:|---:|---:|---:|
| B | +4.89 | +2.34 | +3.78 | +5.57 | +0.13 | +0.06 |
| C | +1.13 | -1.02 | +0.19 | +0.27 | -0.13 | -0.07 |
| C2 | +7.10 | -0.13 | +3.82 | +5.63 | -0.04 | -0.02 |

## Training and evaluation time

| Model | Epochs run / selected | Train seconds | Validation seconds | Evaluation seconds (WG / CoFly) |
|---|---:|---:|---:|---:|
| A | 20 / 19 (historical) | 269.32 total historical epoch time | included | 14.89 / 245.72 |
| B | 50 / 43 | 1137.27 | 102.14 | 21.28 / 569.64 |
| C | 50 / 46 | 1135.86 | 102.43 | 36.21 / 476.12 |
| C2 | 17 / 9 | 386.08 | 34.22 | 22.05 / 468.13 |

B/C/C2 trained locally on Apple M3 Pro MPS, float32, seed 42; evaluation used CPU batch 1 for all four checkpoints. No paid hardware was used. Loss/validation curves: [B](../research/multidata/B_curves.png), [C](../research/multidata/C_curves.png), [C2](../research/multidata/C2_curves.png).

## Candidate gate and deployment decision

Combined candidate preferred **before test evaluation** by validation F1: **C2**. Both combined runs remain in the results; C2 is not a compute-matched single-factor ablation.

- B: predefined numerical gate **failed**. Original default preserved.
- C: predefined numerical gate **failed**. Original default preserved.
- C2: predefined numerical gate **failed**. Original default preserved.

Gate: original-field F1 at least +0.5pp, recall at least baseline−1pp, crop IoU at least baseline−1pp, and independent CoFly F1 at least +0.5pp. Passing this numerical gate alone does not authorize a new default: regression/resource tests and data/model rights must also pass. Combined weights remain local research-only under unresolved WeedMap data-rights scope. No live Render update occurred.

Sannidhi's SegFormer test score is **unverified/unavailable**: the pushed table compares validation to baseline test, and weights/training manifests/test reports were not supplied. It is excluded from rankings. This run does not prove Indiana accuracy or broad field generalization. CoFly tests cotton, uses a weed-positive annotated subset, and contains correlated overlapping views. One seed and one independent field do not establish statistical robustness. WeedMap has no suitable independent RGB test because map groups overlap; no training-set result is presented as a test score.

Numerical source-macro and pixel-pooled binary aggregates, complete scene confusion counts, three-class matrices, checkpoint/config fingerprints and logs are in the linked evidence. The pixel-pooled aggregate is dominated by CoFly and cannot justify promotion. Representative original/ground-truth/A/B/C/FP/FN image comparisons stay in ignored local evaluation outputs; no raw collaborator imagery is published.

## Interpretation and next experiment

C2 changes original-field F1 by +0.04pp relative to B, but changes external CoFly F1 by -0.17pp. That small original-field difference is not evidence that adding WeedMap improves generalization. The replay follow-up also changes initialization, learning rate and compute, so it does not isolate a data-only effect.

All independent-field weed F1 scores are below 2%. No practically useful new-field performance was demonstrated; no candidate is ready for deployment.

Crop appearance, sensor/radiometric distribution and ground-resolution shift are plausible failure mechanisms, not isolated causal findings from this experiment. Dtype scaling alone is not sensor calibration.

Highest-value next experiment: obtain permission and blinded expert soil/crop/weed/uncertain labels for the existing 25 private Indiana corn regions; hold that field out from adaptation and compare the frozen candidates once. Any subsequent fine-tuning requires different training/validation fields. Add independent soybean fields before making soybean claims. Do not tune these four models on CoFly test labels after inspecting these results.

In the inspected CoFly comparison, all four models flag cotton rows while missing many annotated inter-row weeds. This is a qualitative observation on the saved example, not a separate accuracy estimate or a causal diagnosis. Six comparisons remain local under `results/multidata_evaluation/comparisons/`; [reproduction and example index](MULTI_DATASET_TRAINING.md).
