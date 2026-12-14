# Generalization evaluation — December 13, 2026

**Study snapshot:** the later [existing-label follow-up](EXISTING_LABEL_IMPROVEMENT.md) adds WE3DS and new spatial/site splits. Its [measured results](EXISTING_LABEL_RESULTS.md) are separate. Carrot-Weed and LCAS carrots are training data in that follow-up; their original holdout results below remain historical evidence.

The preregistered **validation** rule selected ResNet18 + augmentation for research comparisons, with crop harm considered before test results. This is not an operational deployment approval. On the fresh Carrot-Weed ground collection, weed F1 is **1.47%**, versus **10.56%** for the existing WG-only model (-9.10 percentage points). On the previously inspected CoFly aerial diagnostic it is **2.30%**, versus **1.89%** (+0.42 points). These results do not establish Indiana corn/soybean accuracy or broad aerial generalization.

[All models, including failed runs and crop harm](MODEL_BENCHMARKS.md) · [Complete scene/field confusion counts](../research/expansion/benchmark_summary.json) · [Density strata](../research/expansion/density_strata.json).

**Fresh-test conclusion:** all new models underperform the existing WG-only model on Carrot-Weed. The selected research model has only 0.83% weed recall there; lower crop false positives do not compensate for missing almost all reference weeds. The weakest listed external domain for that model is the fresh Carrot-Weed ground collection, weed F1 **1.47%**. Fresh and legacy roles remain separate.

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
