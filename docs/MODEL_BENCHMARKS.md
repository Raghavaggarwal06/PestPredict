# Model benchmarks — December 13, 2026

**Study snapshot:** the later [existing-label follow-up](EXISTING_LABEL_IMPROVEMENT.md) adds WE3DS and new spatial/site splits. Its [measured results](EXISTING_LABEL_RESULTS.md) are separate. Carrot-Weed and LCAS carrots are training data in that follow-up; their original holdout results below remain historical evidence.

All values below are **measured**, with weed softmax threshold 0.5, native 256 px windows, 64 px overlap and Hanning probability blending. Three-class IoU uses argmax separately. FPR is FP/(TN+FP); FNR is FN/(TP+FN); crop→weed FP is threshold-positive pixels among reference crop pixels. No background-dominated overall accuracy is reported. Undefined or unavailable metrics are N/A.

[Complete numerical evidence](../research/expansion/benchmark_summary.json) · [Model/data locks](../research/expansion/locked_models.json) · [Extra frozen comparators](../research/expansion/additional_locked_models.json) · [Dataset roles](DATASET_SELECTION_STRATEGY.md).

A0 is the original bundled model; A is the previous improved WG-only U-Net; A2 is the previous combined C2. B/C/D are this study's new runs. These labels differ from the older December 9 experiment letters; see the model names. The old reported benchmark files are unchanged. A's CPU replay exactly matched the old confusion matrix; contemporaneous comparisons here use shared MPS batch 8 inference, so tiny numerical differences from the historical CPU batch 1 report are possible.

![Field comparisons; numerical results only](../research/expansion/field_benchmarks.png)

## Fresh independent ground-camera test

All 39 Carrot-Weed images are held out as one conservative collection/field component. It is not an aerial or Indiana test. Percentages:

| Model | Field/domain | Weed P% | R% | F1% | IoU% | FPR% | FNR% | Crop IoU% | Mean IoU% | Crop→weed FP% |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original U-Net | negotino-carrots-entire-collection | 8.33 | 12.12 | 9.88 | 5.20 | 8.42 | 87.88 | 5.36 | 30.40 | 24.53 |
| Existing WG-only U-Net | negotino-carrots-entire-collection | 8.04 | 15.40 | 10.56 | 5.58 | 11.12 | 84.60 | 10.09 | 30.96 | 26.30 |
| Previous combined C2 | negotino-carrots-entire-collection | 6.68 | 7.28 | 6.97 | 3.61 | 6.42 | 92.72 | 13.24 | 31.56 | 15.66 |
| New mixture U-Net | negotino-carrots-entire-collection | 7.74 | 6.32 | 6.96 | 3.61 | 4.76 | 93.68 | 16.93 | 32.71 | 7.14 |
| ResNet18 U-Net | negotino-carrots-entire-collection | 7.69 | 2.13 | 3.33 | 1.69 | 1.61 | 97.87 | 17.34 | 32.94 | 3.56 |
| ResNet18 + augmentation | negotino-carrots-entire-collection | 6.43 | 0.83 | 1.47 | 0.74 | 0.76 | 99.17 | 17.24 | 32.32 | 1.37 |

## Independent validation fields — full native images after selection

These 40 full images were evaluated after the selected checkpoint hashes were locked. Epoch/candidate selection used central 1024 px crops, reported separately below. Full-image scores cannot retroactively select another model.

| Model | Field/domain | Weed P% | R% | F1% | IoU% | FPR% | FNR% | Crop IoU% | Mean IoU% | Crop→weed FP% |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original U-Net | lcas_carrots-2017-entire-field | 47.24 | 25.61 | 33.21 | 19.91 | 4.81 | 74.39 | 2.14 | 35.99 | 49.11 |
| Original U-Net | lcas_onions-2017-entire-field | 12.11 | 51.50 | 19.61 | 10.87 | 12.89 | 48.50 | 8.19 | 34.80 | 55.08 |
| Existing WG-only U-Net | lcas_carrots-2017-entire-field | 58.38 | 23.82 | 33.84 | 20.36 | 2.86 | 76.18 | 26.05 | 45.21 | 25.80 |
| Existing WG-only U-Net | lcas_onions-2017-entire-field | 12.03 | 49.17 | 19.33 | 10.70 | 12.40 | 50.83 | 20.50 | 38.78 | 34.11 |
| Previous combined C2 | lcas_carrots-2017-entire-field | 55.24 | 7.97 | 13.92 | 7.48 | 1.09 | 92.03 | 32.94 | 43.39 | 9.77 |
| Previous combined C2 | lcas_onions-2017-entire-field | 19.18 | 43.08 | 26.54 | 15.30 | 6.26 | 56.92 | 12.48 | 39.95 | 42.12 |
| New mixture U-Net | lcas_carrots-2017-entire-field | 48.98 | 31.96 | 38.68 | 23.98 | 5.60 | 68.04 | 19.85 | 45.36 | 46.80 |
| New mixture U-Net | lcas_onions-2017-entire-field | 7.14 | 63.28 | 12.83 | 6.85 | 28.40 | 36.72 | 1.96 | 22.47 | 73.71 |
| ResNet18 U-Net | lcas_carrots-2017-entire-field | 56.27 | 44.23 | 49.53 | 32.91 | 5.79 | 55.77 | 12.11 | 44.74 | 56.21 |
| ResNet18 U-Net | lcas_onions-2017-entire-field | 24.84 | 54.84 | 34.19 | 20.62 | 5.73 | 45.16 | 8.79 | 40.64 | 44.90 |
| ResNet18 + augmentation | lcas_carrots-2017-entire-field | 63.79 | 31.20 | 41.91 | 26.51 | 2.98 | 68.80 | 31.01 | 49.72 | 27.36 |
| ResNet18 + augmentation | lcas_onions-2017-entire-field | 30.06 | 47.21 | 36.73 | 22.50 | 3.79 | 52.79 | 12.04 | 42.81 | 38.47 |

## Previously inspected aerial diagnostic

All 201 CoFly masks, one cotton field. Weed/nonweed only: crop and soil cannot be separated, so crop/mean IoU and crop-specific FP are unavailable. This source was unseen during training but its previous results were known; it is not a new blind test.

| Model | Field/domain | Weed P% | R% | F1% | IoU% | FPR% | FNR% | Crop IoU% | Mean IoU% | Crop→weed FP% |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original U-Net | CoFly cotton (legacy) | 0.99 | 7.88 | 1.76 | 0.89 | 41.54 | 92.12 | N/A | N/A | N/A |
| Existing WG-only U-Net | CoFly cotton (legacy) | 1.06 | 8.66 | 1.89 | 0.95 | 42.70 | 91.34 | N/A | N/A | N/A |
| Previous combined C2 | CoFly cotton (legacy) | 0.97 | 7.62 | 1.72 | 0.87 | 41.20 | 92.38 | N/A | N/A | N/A |
| New mixture U-Net | CoFly cotton (legacy) | 1.13 | 9.62 | 2.03 | 1.02 | 44.23 | 90.38 | N/A | N/A | N/A |
| ResNet18 U-Net | CoFly cotton (legacy) | 1.05 | 9.55 | 1.89 | 0.95 | 47.58 | 90.45 | N/A | N/A | N/A |
| ResNet18 + augmentation | CoFly cotton (legacy) | 1.28 | 11.85 | 2.30 | 1.17 | 48.37 | 88.15 | N/A | N/A | N/A |

## Original-field spatial regression

The same 26 WeedsGalore test scenes remain excluded from training. They share a physical field and capture conditions with the training split; this measures legacy regression, not independent-field generalization.

| Model | Weed P% | R% | F1% | IoU% | Crop IoU% | Mean IoU% |
|---|---:|---:|---:|---:|---:|---:|
| Original U-Net | 76.33 | 87.58 | 81.57 | 68.87 | 56.44 | 74.25 |
| Existing WG-only U-Net | 81.22 | 89.92 | 85.35 | 74.45 | 65.53 | 79.28 |
| Previous combined C2 | 83.43 | 87.45 | 85.39 | 74.50 | 65.83 | 79.45 |
| New mixture U-Net | 55.30 | 93.03 | 69.37 | 53.10 | 17.06 | 55.21 |
| ResNet18 U-Net | 78.44 | 88.66 | 83.24 | 71.29 | 64.43 | 77.83 |
| ResNet18 + augmentation | 78.01 | 87.10 | 82.30 | 69.93 | 58.46 | 75.41 |

## Locked selection and training cost

| Model | Central validation macro F1% | Central crop→weed FP% | Eligible against A crop harm? | Epochs/best | Training/validation seconds |
|---|---:|---:|---|---|---|
| Existing WG-only U-Net | 32.81 | 22.01 | reference | preserved | not retrained |
| New mixture U-Net | 25.03 | 50.16 | False | 13/5 | 309.1/91.3 |
| ResNet18 U-Net | 49.51 | 41.00 | False | 28/20 | 469.8/142.7 |
| ResNet18 + augmentation | 42.99 | 21.99 | True | 30/29 | 849.3/255.9 |

Validation-selected eligible candidate: **D**. No final-test score influenced this choice. Research model for image comparisons under the validation rule: **D**; this does not make it operationally eligible. No model is promoted.

[Generalization, density strata and limitations](GENERALIZATION_EVALUATION.md) · [Training recipes, run histories and reproduction](MULTI_SOURCE_TRAINING.md) · [Deployment decision](MODEL_DEPLOYMENT_DECISION.md).

## Local runtime and memory

Apple M3 Pro 18 GiB, float32 MPS, seed 42; paid compute $0. Peak RSS is the cumulative process high-water mark; MPS driver memory is a sample at run end, not a continuous peak or a Render guarantee. Wall time includes checkpoint/report overhead.

| Run | Parameters | Wall seconds | Peak RSS MiB | MPS driver sample MiB |
|---|---:|---:|---:|---:|
| New mixture U-Net | 1,097,715 | 400.5 | 2999.2 | 2108.1 |
| ResNet18 U-Net | 12,472,419 | 613.1 | 3030.4 | 2138.8 |
| ResNet18 + augmentation | 12,472,419 | 1105.7 | 3053.3 | 2138.8 |

[Acquisition timing](../research/expansion/acquisition/phenobench.json) distinguishes the initial approximately 711-second archive transfer from cached verification/extraction. [Preparation timing](../research/expansion/preparation_timing.json) is approximately 179 seconds derived from artifact timestamps; it is not a separately instrumented measurement. No paid or external compute was used.
