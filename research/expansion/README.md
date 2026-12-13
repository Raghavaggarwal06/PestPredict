# AgriGuard expansion evidence — December 13, 2026

This directory contains public-safe numeric evidence, configurations, input identities and numeric figures. It contains no raw images, coordinates, probability arrays or new weights.

| Current role | Meaning | Relation to December 9 study |
|---|---|---|
| A0_original | Original bundled base16 U-Net | Old A |
| A | Existing improved WG-only base24 U-Net | Old B |
| A2_previous_combined | Previous WG+WeedMap replay model | Old C2 |
| B | New scratch base24 three-source mixture | Newly trained |
| C | New ImageNet ResNet18 encoder U-Net | Newly trained |
| D | Same pretrained model with stronger augmentation | Newly trained; validation-selected research comparison |

D was selected under the preregistered relative crop-harm filter before the fresh test. It is **not** approved for deployment: it failed fresh-field transfer and full-image crop safety, lacks new aerial test coverage, and has unresolved commercial rights.

- `protocol.json`, `stratification_plan.json`: recorded before new test predictions.
- `dataset_manifest.json`: actual 961 training images, two validation fields and one fresh ground collection; source hashes and conservative site groups. It references ignored caches; it is not the data itself.
- `locked_models.json`, `additional_locked_models.json`: checkpoint fingerprints and validation-only selection. No test-based reselection.
- `*_run.json`, `*_history.json`, `*_config.json`, `*_provenance.json`: actual training runs, seed, class/source weighting, hardware, memory/time and best-checkpoint identity.
- `*_val_native.json`: post-lock full-image validation, distinct from central-crop epoch selection.
- `*_test_native.json`: fresh Carrot-Weed ground collection; not a drone or Indiana test.
- `*_cofly_legacy.json`: previously inspected aerial cotton diagnostic; binary labels only.
- `*_weedsgalore_legacy.json`: original-field spatial regression; not an unseen field.
- `A_reproduction.json`: exact CPU confusion-matrix replay of the old WG-only result.
- `normalization_control.json`: same-image input storage quantization control on legacy validation only.
- `benchmark_summary.json`, `density_strata.json`, `final_summary.json`: complete comparison and descriptive strata, including every failure.
- `field_benchmarks.png`, `*_curves.png`: numeric plots only.
- `local_example_index.json`: filenames of six local original/reference/prediction/FP/FN comparisons under ignored `results/expansion_comparisons/`; no images or coordinates are embedded.
- `payload_audit.json`, `acquisition/`, `preparation_timing.json`, `throughput.json`, `compute_selection.json`, `repository_review.json`, `verification.json`: source contracts, download integrity/limitations, timing scopes, actual hardware/account probes and preserved original artifacts.

[Research results](../../docs/MODEL_BENCHMARKS.md), [generalization limits](../../docs/GENERALIZATION_EVALUATION.md), [reproduction](../../docs/MULTI_SOURCE_TRAINING.md), [deployment decision](../../docs/MODEL_DEPLOYMENT_DECISION.md). No field-level interval is manufactured from correlated image pixels. No private collaborator masks or model-generated labels enter training.
