# Model card — baseline RGB U-Net

**Purpose:** research crop/weed segmentation from UAV imagery, followed by operator review. Not validated for autonomous spraying, dosing, crop-damage decisions or broad farm generalization.

**Meaning of prediction:** classification of vegetation/background already visible in the supplied image. No future weed-emergence, spread or growth forecast is produced.

**Model:** from-scratch three-level U-Net, widths 16/32/64 and bridge 128, GroupNorm, bilinear decoder, 488,739 parameters; RGB channels. Classes background=0, crop/maize=1, merged weed=2. The softmax weed channel is uncalibrated. uint16/65,535 and uint8/255 input scaling; no per-image display stretching enters the model.

**Training:** WeedsGalore, 104 source scenes; 26 validation and 26 held-out test scenes. Official spatial groups keep repeat locations together, but the same field and capture dates occur across splits. This is **not independent acquisition-session or field validation**. Weighted cross entropy + 0.5 weed Dice; AdamW lr 0.001, batch 4, seed 42, 20 epochs, early-stop patience 5; epoch 19 selected by lowest validation loss. Actual original MPS epoch processing total: 269.32 seconds.

**Measured full-test result:** precision **76.33%**, recall **87.58%**, F1 **81.57%**, IoU **68.87%**; 9.36 million valid pixels; fixed threshold 0.5. Confusion counts TN=8,727,703; FP=135,061; FN=61,763; TP=435,473. True weed prevalence 5.31%; predicted positive coverage 6.10%. [Immutable numerical evidence](../results/test/metrics.json), [detailed historical evaluation](EVALUATION.md).

**Weights:** small bundled `samples/model/unet_rgb.pt`, SHA256 `98a30904d5ce0a00cb0acfec768616707ed200604d758c440c2de63301de88cd`. Trusted local checkpoint only; loading uses `weights_only=True`. It is the original trained model, not a newly improved architecture. Own weight licensing remains undecided; training-data attribution is in [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).

**Known failures:** weak early-stage scenes, small weeds, crop confusion, domain/radiometric/GSD shift, residue and illumination; no multi-seed/field-level uncertainty estimate. RGB orthomosaic accuracy and Indiana transfer are unmeasured. Empty synthetic predictions are retained. Private unlabeled imagery is not used for benchmark computation or training.

**Next evidence:** expert-reviewed labels on independently held-out fields; confirm crop/task classes, fit adaptation only on other training/validation fields, and compare unchanged test inputs/masks/aggregation. No commercial accuracy, savings or PIX4D superiority claim is supported.

## Additional research checkpoints — December 9, 2026

The [multi-dataset study](MULTI_DATASET_TRAINING.md) adds 24-base-channel U-Nets (1,097,715 parameters), trained on WeedsGalore alone (B), mixed WeedsGalore/WeedMap from scratch (C), and mixed-data replay initialized from B (C2). Genuine RGB/dtype normalization, class meanings and the 0.5 operating threshold remain explicit. Best epochs use only the original WeedsGalore validation scenes. The [measured comparison](MODEL_COMPARISON.md) separately reports unchanged original-test metrics, crop/mean IoU, complete confusion matrices and independent CoFly cotton-field binary metrics, including failed candidates.

These checkpoints are local research artifacts under `results/multidata_*_v1/best.pt`; locked hashes and configurations are in [research/multidata](../research/multidata/). Combined-data rights are unresolved because ETH's dataset record is noncommercial while its bundled license text refers to software. No new weights were published or deployed. CoFly crop/soil separation is absent, WeedMap maps overlap, and no Indiana corn/soybean ground truth was used. A local selector offers only numerical-gate-passing, fingerprint-matched candidates and keeps the original as default; hosted mode always keeps the original. New predictions remain uncalibrated and require review.

**Measured transfer failure:** on all 201 expert-masked images from one entirely unseen CoFly cotton field, weed F1 is 1.76% for the original model, 1.89% for B, 1.63% for C and 1.72% for C2. C2 reaches 85.39% F1 on the original German test scenes, but this does not establish better new-field accuracy. All new candidates failed the promotion gate and are absent from the real model menu. B/C/C2 CPU inference/GIS and isolated C2 Streamlit interface tests passed; engineering compatibility is separate from agronomic accuracy. No model is ready for new-field deployment on this evidence.

## AgriGuard multi-source expansion — December 13, 2026

**No new model is approved or deployed.** This is a separate local research comparison, preserving every historical metric and the original bundled weight. [Complete measured benchmarks](MODEL_BENCHMARKS.md), [field generalization](GENERALIZATION_EVALUATION.md), and [deployment decision](MODEL_DEPLOYMENT_DECISION.md).

Training uses 104 original WG scenes,557 valid WeedMap RGB tiles and 300 seeded/date-balanced PhenoBench official-train images:961 images,7,699 patches. The two Bonn sources are kept in one conservative site group; there are only two independent training site groups, not three proven independent fields. Two LCAS ground-camera fields provide validation. The entire39-image Carrot-Weed collection is a fresh ground-level test; its exact number of farms is unknown and its frames are treated as one component. CoFly remains a previously inspected external aerial diagnostic, not a new blind test.

New scratch base24 U-Net (B), ImageNet ResNet18-encoder U-Net (C) and the same pretrained architecture with a validation-triggered augmentation recipe (D) were actually trained on M3 Pro MPS, seed 42. The ResNet18 models have12,472,419 parameters and apply documented ImageNet mean/std internally after dtype scaling; encoder BatchNorm running statistics remain fixed. Model loading is explicit in the research module; no new architecture is wired into the application default.

Checkpoint selection used central 1024 px crops from all 20 images in each independent validation field, always threshold 0.5. D was the eligible research comparison under the preregistered relative crop-harm filter. That narrow pass does not establish whole-image crop safety: full native validation has more crop false positives than A. On the fresh Macedonian collection, **A's weed F1 is 10.56%;D's is 1.47%, recall0.83%**. All new models underperform A there. On the previously inspected CoFly aerial diagnostic,D reaches2.30% F1 versus1.89% for A; precision/recall remain inadequate. This exposes severe transfer failure rather than an improvement to advertise. Complete native original/C2/new-model and legacy aerial results, false positives/missed weeds and normalization controls are recorded separately.

There is no fresh independent aerial test in this executed study and no Indiana corn/soybean reference label. Too few field units and one seed preclude a reliable field-level uncertainty interval. Ground-camera transfer and within-field spatial scores are not universal aerial accuracy. No model prediction, green vegetation rule, crop-row assumption or private collaborator region was used as training truth.

PhenoBench archive/current-web license notices conflict; stricter noncommercial terms are retained. Other noncommercial/restricted source and encoder rights are not commercially cleared. New checkpoints stay local in`results/expansion_B_v1`, `results/expansion_C_v1`, and`results/expansion_D_v1`. Only numerical results/charts, configs, manifests and tests are published. The original code/weight license remains undecided, and the software remains a research decision-support prototype requiring operator review.


## Existing-label follow-up — December 13, 2026

[Methods](EXISTING_LABEL_IMPROVEMENT.md) and [measured results](EXISTING_LABEL_RESULTS.md) document four additional ResNet18 U-Net runs, 256/512-pixel context, canonical image scale, source-balanced/partial-label training and fixed probability ensembles. Training uses existing published expert masks; no new agronomist or private annotation was required. Full native expert grids select epochs and score tests at threshold 0.5.

The validation-selected corn ensemble reaches **86.54% F1, 76.27% IoU, 83.88% precision and 89.37% recall**, with **85,419 FP and 52,836 FN pixels** on the existing 26-scene spatial holdout. This is a retrospective within-field result. The previous strongest combined C2 recorded 85.39% F1 / 74.50% IoU in the earlier study; the corn-only reference recorded 85.35% / 74.45%. These are one-seed research comparisons, not confidence bounds or Indiana aerial accuracy. No old benchmark/model file was replaced.

Transfer models admit all 39 Carrot-Weed and 20 LCAS-carrot images to training, retire their former holdout roles, and use buffered CoFly/WE3DS2020 regions. WE3DS2021 supplies a reserved site/year test on the same experimental farm using ground-camera imagery. WeedMap's retrospective aerial collection test has possible site overlap with PhenoBench training for transfer models. Source-specific crop harm, failed gates and both unchanged/optimized existing-model controls are retained in the results report.

No private collaborator image, crop-row guess or model-generated mask supplies training truth. Private saved-region comparisons remain unverified and local. New weights, imagery and geographic coordinates remain outside Git; the application's bundled default and model menu are not promoted by a within-field gain.


The validation-selected transfer diagnostic T256 measures **65.66% weed F1 / 48.87% IoU** on the reserved WE3DS 2021 acquisition site (same farm, ground camera), compared with **27.43% / 15.90%** for the existing corn-only baseline. Its **13.02% crop→weed FP** remains high. Secondary T512 reaches 69.81% F1 there but was not selected by validation. Both mixtures fail the corn/onion validation constraints; the native WeedMap collection diagnostic also regresses. The report separately marks any post-hoc replay of the already-locked GSD policy, retaining every preregistered failure and selection. No new expert was requested, and no private accuracy was manufactured.
