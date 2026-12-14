# Measured follow-up results — December 13, 2026

Validation-selected corn specialist: **S512**. Validation-selected transfer diagnostic: **T256**. Selection eligibility is recorded below; a selected ineligible diagnostic is not a promotion recommendation.

The original reported benchmark and bundled model are unchanged. Every number below uses published expert masks and threshold 0.5. This is present-image segmentation, not a future-weed forecast.

| Model | Policy | WG F1 / IoU | CoFly F1 / IoU | WE3DS2021 F1 / IoU | WeedMap F1 / IoU |
|---|---|---:|---:|---:|---:|
| A_native | native | 85.35 / 74.45 | 1.16 / 0.58 | 27.43 / 15.90 | 50.00 / 33.34 |
| A | native | 85.35 / 74.45 | 1.16 / 0.58 | 27.43 / 15.90 | 50.00 / 33.34 |
| S256 | gsd_flip | 84.51 / 73.17 | 0.79 / 0.40 | 21.36 / 11.95 | 36.47 / 22.30 |
| S512 | gsd_flip | 86.02 / 75.48 | 2.31 / 1.17 | 2.21 / 1.12 | 12.73 / 6.80 |
| T256 | gsd | 82.28 / 69.89 | 52.74 / 35.82 | 65.66 / 48.87 | 33.30 / 19.97 |
| T512 | gsd_flip | 84.29 / 72.85 | 57.51 / 40.36 | 69.81 / 53.62 | 28.84 / 16.85 |

Scores are percentages. WeedMap uses the predeclared native policy for all models; other columns use each model’s validation-locked policy. A is the existing WG-only research baseline, not the older bundled checkpoint. S models use WG labels only; T models use six verified label sources. Native expert grids and pixel coverage are unchanged across methods.

**Test scope:** WG 26 and CoFly 36 are retrospective within-field spatial holdouts. WeedMap 557 images come from one previously researched aerial sugar-beet field component; none of the A/S/T checkpoints trained on WeedMap images, but possible site overlap with PhenoBench training prevents an independent-site claim for T. WE3DS 256 is the reserved 2021 acquisition site, separated from 2020 training/validation but on the same experimental farm and photographed from the ground. None establishes Indiana aerial performance. Carrot-Weed and LCAS carrots are now training data and supply no new held-out metrics.

| Model | Validation eligibility | Reasons |
|---|---|---|
| A_native | Control | Existing model reference; candidate constraints compare to A_native |
| A | Control | Existing model reference; candidate constraints compare to A_native |
| S256 | True | All intended source constraints pass |
| S512 | True | All intended source constraints pass |
| T256 | False | weedsgalore:F1 does not improve; weedsgalore:crop/nonweed false positives increase >1pp; lcas_onions:crop/nonweed false positives increase >1pp |
| T512 | False | weedsgalore:F1 does not improve; weedsgalore:crop/nonweed false positives increase >1pp; lcas_onions:crop/nonweed false positives increase >1pp |

## Previous multi-source model controls

Prior D is the earlier validation-selected ResNet18 model trained on WG, WeedMap and PhenoBench. Both unchanged native inference and its new globally validation-selected inference policy were fixed before new-site testing. Global policy selection trades performance between sources; both are reported. WeedMap cannot test this model because it trained on those images.

| Control | Source | F1 / IoU | Recall | Crop→weed FP |
|---|---|---:|---:|---:|
| Prior multi-source D native | weedsgalore | 82.30 / 69.93 | 87.10 | 15.50 |
| Prior multi-source D native | cofly | 1.48 / 0.74 | 12.61 | N/A |
| Prior multi-source D native | we3ds | 23.29 / 13.18 | 15.96 | 8.90 |
| Prior multi-source D | weedsgalore | 82.48 / 70.18 | 87.19 | 14.82 |
| Prior multi-source D | cofly | 1.60 / 0.81 | 13.77 | N/A |
| Prior multi-source D | we3ds | 36.94 / 22.65 | 44.88 | 40.60 |

## Fixed corn ensembles

Both methods average A and one specialist with weights 0.5/0.5 on the native pixel grid. Weights and threshold were fixed before testing; eligibility and choice use corn validation only. They have no fresh-site or independent-field performance claim.

| Ensemble | Validation F1 | Test precision | Test recall | Test F1 | Test IoU | Crop→weed FP |
|---|---:|---:|---:|---:|---:|---:|
| E256 | 84.06 | 83.51 | 88.31 | 85.84 | 75.19 | 5.20 |
| E512 | 84.60 | 83.88 | 89.37 | 86.54 | 76.27 | 3.31 |

Corn ensemble selected by validation: **E512**, eligibility **True**.

## Pixel errors and crop harm

| Model | Source | FP pixels | FN pixels | Recall | Crop→weed FP |
|---|---|---:|---:|---:|---:|
| A_native | weedsgalore | 103,381 | 50,106 | 89.92 | 7.70 |
| A_native | cofly | 15,579,465 | 949,551 | 9.24 | N/A |
| A_native | we3ds | 6,024,484 | 2,268,623 | 40.86 | 60.35 |
| A_native | weedmap | 3,367,622 | 567,844 | 77.61 | 40.32 |
| A | weedsgalore | 103,381 | 50,106 | 89.92 | 7.70 |
| A | cofly | 15,579,465 | 949,551 | 9.24 | N/A |
| A | we3ds | 6,024,484 | 2,268,623 | 40.86 | 60.35 |
| A | weedmap | 3,367,622 | 567,844 | 77.61 | 40.32 |
| S256 | weedsgalore | 76,504 | 77,433 | 84.43 | 3.58 |
| S256 | cofly | 13,761,785 | 987,228 | 5.64 | N/A |
| S256 | we3ds | 5,677,234 | 2,698,956 | 29.65 | 46.03 |
| S256 | weedmap | 7,412,724 | 317,268 | 87.49 | 84.46 |
| S512 | weedsgalore | 78,566 | 62,640 | 87.40 | 2.52 |
| S512 | cofly | 17,430,753 | 830,694 | 20.60 | N/A |
| S512 | we3ds | 332,041,531 | 81,878 | 97.87 | 92.79 |
| S512 | weedmap | 33,719,549 | 71,284 | 97.19 | 96.27 |
| T256 | weedsgalore | 107,815 | 74,336 | 85.05 | 7.10 |
| T256 | cofly | 711,572 | 416,678 | 60.17 | N/A |
| T256 | we3ds | 2,310,718 | 832,182 | 78.31 | 13.02 |
| T256 | weedmap | 7,846,734 | 462,073 | 81.78 | 85.13 |
| T512 | weedsgalore | 98,904 | 62,939 | 87.34 | 3.07 |
| T512 | cofly | 519,601 | 414,297 | 60.40 | N/A |
| T512 | we3ds | 1,697,779 | 868,977 | 77.35 | 9.55 |
| T512 | weedmap | 3,641,686 | 1,495,012 | 41.04 | 18.23 |

CoFly negatives combine cotton and soil, so crop harm is **N/A**, not zero. Its nonweed FPR is available in the machine-readable metrics. False positives/negatives are pixel counts, not individual plants. Per-date and labeled-crop-presence strata are in `research/improvement/test_strata.json`; images without separable crop labels are excluded from crop-presence strata.

## Resources and reproduction

| Run | Epochs | Training seconds | Validation seconds | Total seconds | Process peak RSS GiB |
|---|---:|---:|---:|---:|---:|
| S256 | 22 | 296.6 | 24.9 | 321.9 | 1.45 |
| S512 | 27 | 1279.7 | 44.9 | 1325.4 | 1.50 |
| T256 | 40 | 658.8 | 398.2 | 1058.3 | 5.44 |
| T512 | 40 | 2045.6 | 452.9 | 2500.0 | 5.44 |

The four model runs totaled 86.8 minutes on the local Mac M3 Pro/MPS, with no paid compute. Runtime excludes download, final comparison and private previews. RSS is the process high-water mark and can include preceding runs in that process; ending MPS driver allocation is not peak GPU memory. Checkpoint hashes, source roles, train/validation IDs, loss weights, environment and full histories are saved as numerical artifacts. Weights remain ignored locally.

[Method, sources, limitations and exact commands](EXISTING_LABEL_IMPROVEMENT.md). [Numeric summary](../research/improvement/summary.json). [Comparison plot](../research/improvement/comparison.png).

No new model is automatically deployed. Rights and independent aerial safety/performance requirements remain unresolved. A same-farm ground-site improvement or within-field corn improvement must not be advertised as verified weed detection on Dhyan’s unlabeled field.

## Post-hoc check of the already-locked aerial preprocessing

The preregistered WeedMap comparison above deliberately used native input for every model. After observing that failure, this additional compatibility check applies T256's already-locked GSD policy to all 557 images. Source nominal GSD is 9.4–10.7 mm/pixel; the frozen rule upsamples to nominal 2.5 mm/pixel and restores probabilities to the unchanged native expert grid. No model, threshold, scale factor, selection rule or primary test result changes.

This is **post hoc**, prompted by the native failure: it is not a new blind test or a basis for model selection. Possible PhenoBench training-site overlap also remains. The native failure is retained in the table and figure.

T256 native F1 **33.30%**; locked-policy replay F1 **29.91%**, IoU **17.59%**, recall **53.89%**, crop→weed FP **25.30%**. Existing native reference A is **50.00% F1**.

[Replay plan](../research/improvement/weedmap_locked_policy_replay_plan.json) and [complete numerical evidence](../research/improvement/weedmap_locked_policy_replay.json) are separate from the preregistered comparison.
