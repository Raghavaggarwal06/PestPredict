# Reproducible RGB multi-dataset experiments

The [dataset audit](DATASET_INTEGRATION.md) establishes what the files actually contain. [MODEL_COMPARISON.md](MODEL_COMPARISON.md) records measured outcomes. The original [evaluation](EVALUATION.md) remains the historical baseline. This work does not automatically update Render or change its default model.

## Teammate work reviewed

Sannidhi's remote commit `8c623f3f8ef08eae2b575ecb9b6a827c870bf2b2` adds optional SegFormer MiT-B2/B4 loading, a member-ensemble wrapper, imported Kaggle weights, manifest checksums and model selection. It describes ImageNet initialization, stronger RGB jitter, weed-aware sampling and validation threshold selection. Her branch is preserved, not overwritten or represented as merged.

Only pushed code and documentation were available: no trained weights, Kaggle training implementation/notebook, complete run logs or final test report. The documented accurate-model precision/recall/F1/IoU are approximately **82.0/87.4/84.6/73.4% on validation**, while the U-Net comparator is **test**. Those rows cannot prove improvement on a common test set. The reported 849 training tiles also differ from the original 936; the filtering/provenance cannot be reconstructed from this branch alone.

The importer copies the baseline split provenance when a command flag asserts official training; it does not verify source training manifests. Its probability remapping makes a model-specific raw threshold (e.g. 0.72) act as interface threshold 0.5; that is a threshold remap, not evidence of calibrated probabilities. Its ensemble union favors recall but may increase false positives. None of those unverified weights, threshold changes or default-selection changes were adopted.

The augmentation/sampling ideas were implemented as a new, explicit ablation with tests. The strongest existing **independently reproducible** model is the preserved U-Net. A larger pretrained encoder was not chosen without the teammate artifacts: the RGB comparison keeps a compact compatible architecture and avoids adding a 25–62 million parameter deployment requirement. No claim attributes a measured effect to one recipe component without a single-factor study.

## Experiments and fixed recipe

- **A:** unchanged 488,739-parameter, 16-base-channel original U-Net checkpoint; original historical training, no retraining.
- **B:** new 24-base-channel U-Net trained from scratch on WeedsGalore alone.
- **C:** the same new architecture and recipe, trained from scratch on WeedsGalore plus all compatible WeedMap RGB tiles. CoFly is excluded from training because its soil/crop labels are inseparable; it supplies an entirely withheld external binary test.
- **C2:** a validation-driven follow-up initialized from B, with LR 0.0002, 3:1 WeedsGalore/WeedMap source replay and at most 20 additional epochs/patience 8. Architecture, threshold, augmentation and validation scenes remain unchanged. C1 is retained as the controlled data ablation; C2 changes multiple recorded factors and uses additional compute. Both combined runs are frozen and reported, not selected using external test results.

The new U-Net has 1,097,715 parameters. Both B/C use seed 42, 256px inputs, batch 8, exactly 936 replacement-sampled training tiles per epoch (117 updates), AdamW LR 0.001, cosine decay to 0.00001, weight decay 0.0001, inverse-square-root training-class CE weights plus 0.5 weed Dice, and gradient clipping at 1. C samples sources equally, then gives weed-positive tiles a 1.5× boost within each source; B applies the same within-source rule. Different sampled class frequencies and pooled class weights are saved in each run.

Both select the checkpoint with best weed F1 on the **same 26 full WeedsGalore validation scenes**, threshold fixed at 0.5. Maximum 50 epochs, patience 12, minimum improvement 0.0001. Validation is native-resolution probability blending, not repeated counting of overlapping validation tiles. No test labels choose epochs, learning rates or thresholds. B changes several recorded factors relative to A; C is the source-data ablation against B. There was no exhaustive hyperparameter search or multi-seed study.

Augmentation: shared 0/90/180/270° rotations and horizontal flips; RGB-only brightness gain 0.8–1.2, channel gain 0.9–1.1, offset ±0.025 and gamma 0.8–1.2. Native GSD is retained. Bands are not synthesized, radiometric preview stretch is excluded, and ignore regions remain ignored. See [configuration](../configs/multi_dataset.yaml), [locked plan and pre-test amendment](../research/multidata/plan.json) and [manifests](../research/multidata/dataset_manifest.json). The proposed map holdout was rejected by an image-only overlap audit **before C training or any new test evaluation**. Provisional caches were never used for C training.

## Local reproduction

Use the project virtual environment and requirements in the README. MPS requires an unlocked GPU-accessible macOS process; inside a restricted sandbox it may appear unavailable. CPU is supported with `--device cpu` but takes longer. Optional overlap audit dependency: `pip install 'opencv-python-headless>=4.10,<5'`; it is not a Streamlit runtime requirement.

```bash
# Existing verified WeedsGalore source is expected at data/raw/weedsgalore-dataset.
# Acquisition validates official checksums/CRC before extraction. No cloud upload.
python scripts/acquire_multidata.py weedmap
python scripts/acquire_multidata.py cofly --workers 3
python scripts/check_weedmap_overlap.py

python scripts/multi_dataset.py prepare --prepared data/processed/multidata-wg-v1
python scripts/multi_dataset.py prepare --weedmap data/raw/weedmap/RedEdge \
  --prepared data/processed/multidata-v4
python scripts/audit_multidata.py --prepared data/processed/multidata-v4

python scripts/multi_dataset.py train --prepared data/processed/multidata-wg-v1 \
  --sources weedsgalore --output results/multidata_B_v1
python scripts/multi_dataset.py train --prepared data/processed/multidata-v4 \
  --weedmap data/raw/weedmap/RedEdge --sources weedsgalore weedmap \
  --output results/multidata_C_v1
python scripts/multi_dataset.py train --config configs/multi_dataset_replay.yaml \
  --prepared data/processed/multidata-v4 --weedmap data/raw/weedmap/RedEdge \
  --sources weedsgalore weedmap --output results/multidata_C2_v1

# Only after ALL runs finish: lock hashes, reproduce the original benchmark,
# evaluate A/B/C/C2 identically, then write numeric reports and local figures.
python scripts/report_multidata.py --evaluate
python scripts/compare_multidata_visuals.py
```

Existing experiment outputs are deliberately not overwritten. Choose new prepared/run/evaluation directories for a rerun. Full scene lists, class weights, seeds, software, hardware, durations, configurations, history and best-checkpoint SHA256 are saved. Fixed seeds do not guarantee bitwise identical MPS results across hardware/PyTorch versions. Original benchmark reproduction is checked numerically on CPU.

Evaluation uses CPU batch 1 for every model, original 256px/64px overlap/Hanning blending, dtype normalization and 0.5 weed threshold. Three-class IoU separately uses argmax of all blended channels; it is not the thresholded weed IoU. CoFly has no crop or three-class mean IoU. Dataset-specific binary metrics and a clearly labeled pixel-pooled binary aggregate are reported, together with source-macro results; the large overlapping CoFly source must not hide original-field regression.

No paid compute, Purdue cluster or Modal GPU was used. Local MPS was available and sufficient; no cluster access or payment credentials were assumed. Models, raw data, full probability arrays and image comparisons remain local. Public evidence consists of numerical results, logs, configurations, plots without source imagery, manifests and retrieval/reproduction instructions. New checkpoints can be reproduced locally; published fingerprints identify the original saved artifacts, while reruns can differ in weights/serialization across software versions; no external model artifact was uploaded under unresolved rights.

## Local application integration and artifact access

The original frozen checkpoint remains first/default in the model selector. A local candidate is offered only if its measured original-field and external-field gate passes, the exact checkpoint exists locally and its SHA256 matches the locked evidence. Failed candidates are not offered. The hosted entry always exposes only the original model, even when local results or flags exist. New inference metadata records version, source list and checkpoint fingerprint; the saved-result caption displays that provenance separately from the current model selector.

Run `python -m streamlit run app/streamlit_app.py` for the local application. Numerical eligibility is not public-deployment authorization. Combined weights remain local noncommercial research artifacts; their presence in the selector cannot clear data-use/redistribution restrictions or establish Indiana accuracy. Historical benchmark cards continue to describe the original model. A fresh clone contains numerical evidence and code, but new weights must be reproduced or obtained through a separately authorized artifact transfer; no public checkpoint download is implied.

```bash
python scripts/check_candidate_model.py --checkpoint results/multidata_B_v1/best.pt \
  --output research/multidata/B_engineering_smoke.json
python scripts/check_candidate_model.py --checkpoint results/multidata_C_v1/best.pt \
  --output research/multidata/C_engineering_smoke.json
python scripts/check_candidate_model.py --checkpoint results/multidata_C2_v1/best.pt \
  --output research/multidata/C2_engineering_smoke.json
python -m pytest -q
ruff check src scripts app tests
ruff format --check src scripts app tests
python scripts/smoke_test.py
python scripts/hosted_smoke.py
python scripts/check_public_assets.py
```

**Executed decision:** B, C and C2 all failed the original/external-field promotion gate, so the real local and hosted menus offer only the baseline. A separate isolated C2 AppTest injected a test-only candidate list in memory, ran the actual weights through Field Analysis, checked its displayed fingerprint/version, generated overlays and rethresholded saved probabilities. It did not change the real gate or default. [QA evidence](../research/multidata/qa.json).

Six local comparisons contain RGB, expert truth, all four model masks and their FP/FN/TP errors. Their index is `results/multidata_evaluation/comparisons/index.json`; image panels are not committed. First/middle/last source-ID selection is independent of prediction quality. Published loss curves contain no source imagery.
