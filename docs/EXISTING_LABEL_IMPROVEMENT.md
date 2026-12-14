# Improvement using existing expert labels — December 13, 2026

A train/validation/test split is appropriate for **already labeled imagery**. WeedsGalore already supplies 104 training, 26 validation and 26 test scenes from one German maize field. The follow-up uses those labels, additional published expert masks, and spatial/site holdouts without requesting a new agronomist or inventing ground truth. Dhyan's unlabeled imagery cannot yield supervised accuracy simply by splitting it.

The original bundled checkpoint, reported precision 76.33%, recall 87.58%, and IoU 68.87%, application default and previous failed experiments are preserved. This is research, not a model deployment or a future-weed forecast. Models segment vegetation already visible in an image.

## Data roles fixed before training

| Source | Train images | Validation | Test | Interpretation |
|---|---:|---:|---:|---|
| WeedsGalore |104|26|26|Existing author spatial split; one field; test previously inspected|
| PhenoBench |300|0|0|Same deterministic published-label selection as prior study|
| Carrot-Weed |39|0|0|Old test collection explicitly retired and now training|
| LCAS carrots |20|0|0|Old validation field explicitly retired and now training|
| LCAS onions |0|20|0|Complete ground-camera field for validation|
| WE3DS 2020 |492|63|0|Spatial bands with 5 m exclusion buffer on each side; 380 images excluded|
| WE3DS 2021 |0|0|256|Complete other acquisition site/year withheld; fixed date-proportional hash sample|
| CoFly |113|23|36|Buffered regions of one cotton field; 29 excluded; previously inspected source|

Transfer total: **1,068 training, 132 validation, 318 test images**. The corn specialist uses only WeedsGalore. All crops from one source image share its role. The entire WE3DS 2021 campaign, including images without GPS, is excluded from training and validation. No public manifest contains precise coordinates or coordinate-bearing CoFly filenames.

WE3DS's valid image-center coordinates separate the 2020 and 2021 sites by at least 230.9 m. They are on the same Austrian experimental farm, photographed by a ground stereo rig, not independent commercial farms or Indiana aerial fields. Single-species plots and manual weed removal limit prevalence realism. Its 19 IDs map explicitly: void ignored, soil background, seven crop species crop, ten weed species weed. Public expert labels remove the need for new human annotation for this experiment.

CoFly expert masks identify weeds versus nonweed; nonweed includes cotton and soil. Its training loss uses `-log(p(background)+p(crop))` on nonweed pixels, and never invents crop/soil labels. Crop IoU and crop-specific harm cannot be computed for that source. Long-axis 60th/80th percentile boundaries have 10 m buffers on each side. Minimum retained train/validation and validation/test center distances are 26.6 m and 23.5 m. A half-resolution SIFT audit of 958 nearest cross-region pairs found zero repeated-content warnings. Negative feature matches cannot prove zero overlap or independent fields.

Sources: [WE3DS release and license](https://zenodo.org/records/7457983), [paper](https://www.mdpi.com/1424-8220/23/5/2713). Other source verification, licenses and prior outcomes remain in [the master audit](WEED_DATASET_MASTER_AUDIT.md). Selected WE3DS RGB/masks have ZIP-member CRC, size and SHA256 checks. Two streamed compressed spans totaling 6.75 GB avoid depth data and many small rate-limited requests; only 811 selected RGB/mask pairs are extracted. The full 10.78 GB archive MD5 is explicitly **not** claimed as verified. Downloads and all image arrays remain ignored locally.

## Experiments and selection

Four seed 42 ImageNet ResNet18 U-Net experiments compare native 256 versus 512 contexts on corn alone (S256/S512), and the six-source label mixture at a nominal 2.5 mm/pixel scale (T256/T512). Each has at most 40 epochs, patience 10, 960 source-balanced training crops/epoch, batch 8, AdamW, encoder learning rate 0.0001 and decoder learning rate 0.001, cosine decay, weighted semantic cross entropy or partial-label marginal cross entropy plus 0.5 weed Dice. Encoder batch-normalization statistics stay frozen. Online crop centers use verified training labels: 40% weed, 30% crop where available, 30% uniform. Source-balanced training weights are WeedsGalore 30%, WE3DS 25%, CoFly 15%, and PhenoBench/Carrot-Weed/LCAS carrots 10% each. No project test checkpoint initializes training.

Canonical transfer resizing uses source nominal GSD where verified: WeedsGalore 2.5 mm, PhenoBench 1 mm, WE3DS/LCAS 0.4 mm. WE3DS metadata records varying camera heights 766–1018 mm; the paper-derived 0.4 mm is a nominal approximation, not per-pixel photogrammetric calibration. Carrot-Weed 0.25 and CoFly 0.5 factors are explicitly **appearance-scale assumptions**, not measured GSD. Training jitters canonical scales 0.8–1.25; Carrot-Weed appearance scale spans 0.125–0.5. Source dtype scaling and in-model ImageNet normalization remain explicit. Annotation void retains RGB context; only physical crop padding becomes zero. This corrects the old augmentation's conflation of ignored annotation with input nodata in the new experiment only.

Full validation images select epochs; the older center-only validation shortcut is not reused. Validation compares native, GSD/appearance resizing, and resizing plus mirrored probability averaging. Predictions are restored to unchanged native expert label grids. **Primary threshold remains 0.5.** The corn specialist is selected using corn validation; transfer selection uses equal macro source F1 across all four validation sources. A policy is eligible only if each intended source improves F1, loses at most 2 percentage points of recall and increases crop→weed FP by at most 1 percentage point (CoFly uses overall nonweed FPR). If none passes, the strongest validation diagnostic is clearly marked ineligible.

Before the first new-site inference, checkpoint hashes, manifests, protocol and chosen policies are written to `research/improvement/locked_models.json`. One final test pass follows; no further model/policy retries may use that result. Existing WeedsGalore/CoFly outcomes remain retrospective; formerly held-out Carrot-Weed/LCAS carrots are training evidence only. No pixel-bootstrap interval disguises the very small number of independent sites.

## Reproduction and boundaries

Install optional research dependencies with `python -m pip install -e '.[training-audit,test]'`. With the previously verified public sources and encoder present:

```bash
python scripts/acquire_we3ds_metadata.py
python scripts/plan_we3ds_split.py
python scripts/acquire_we3ds_segments.py
python scripts/plan_cofly_split.py
python scripts/audit_improvement_overlap.py
python scripts/run_improvement.py S256 S512
python scripts/finish_improvement_study.py
python scripts/evaluate_improvement_aerial.py
python scripts/report_improvement.py
pytest -q
```

The split scripts reproduce sanitized plans from ignored source metadata. Existing experiment directories/manifests/test locks are protected against overwrite. Run from a clean research checkout/output layout when reproducing. Never regenerate a different split around an inspected test outcome. No source images, private samples, coordinates or new weights belong in Git. The local runner uses the Mac GPU; measured synthetic 512-pixel batches of 8 fit in 18 GiB unified memory. No paid GPU is needed.

Data/model rights remain source-specific, several include noncommercial restrictions, and the project's own license remains undecided. New checkpoints remain local research artifacts. Operational deployment still requires compatible rights and genuinely independent aerial validation; this does not prevent measuring research improvements now using available labels. Dhyan's saved crops remain an unlabeled inference-only resource, with original files untouched and no private accuracy claims.


## Additional controls fixed before new-site testing

Two corn ensembles average the existing research U-Net and S256 or S512 probabilities with fixed weights 0.5/0.5. Each component keeps its own native inference context. Full corn validation selects eligibility; both methods are reported on the retrospective corn test. No probability-weight or threshold fitting is permitted. The ensemble protocol and component hashes are locked before their test predictions.

The unchanged native existing model (`A_native`) is evaluated alongside its validation-optimized inference policy (`A`), distinguishing preprocessing gains from retraining gains. WeedMap's 557 aerial images are an additional fixed native-policy, retrospective external-source test: all overlapping maps form one sugar-beet field component, and none of the new models or their WG-only baseline trains on it. WeedMap and PhenoBench retain the earlier conservative Bonn-site grouping: possible site overlap with transfer training cannot be excluded. This is a collection holdout, not verified independent-site evidence for T models or a new blind test.

The full measured comparison, pixel FP/FN counts, crop harm, timing, failures and model hashes are in [the results report](EXISTING_LABEL_RESULTS.md). A private saved-crop preview can be generated after the locks exist using `python scripts/preview_improvement_private.py`. It reads only the 25 existing small crops, preserves raster geography, writes unverified candidate outputs under `.private/`, and does not expose them publicly or alter the blinded annotation kit.


The WE3DS2020 image-only audit checked 1,647 nearest cross-region pairs and found no repeated-content warnings; minimum retained image-center separation was 11.51 m. This supplements its 5 m buffers, without proving field independence. The previous validation-selected multi-source ResNet18 model (D) is an additional control with both unchanged native and globally validation-optimized inference, fixed before the new site test. It trained on WeedMap and is excluded from that collection's test.

The methods, configurations, public manifests and safeguards were committed and pushed as `d22bbe7` before reserved-site inference. Software/environment provenance is recorded in `research/improvement/study_provenance.json`. Additional fixed tests and the local-only gallery/report can be sequenced with `python scripts/finish_improvement_outputs.py` after the main study completes.


The native WeedMap diagnostic regressed. A separately marked **post-hoc compatibility replay** applies the selected T256 model's already-locked primary GSD policy to that collection using its existing nominal GSD, without choosing a new model, threshold or scale factor. Native failures and all primary tests remain intact. This replay is not preregistered blind evidence or a new independent-site claim; its plan and metrics are published separately.


## Completed verification and saved examples

All 147 local tests passed. The methods commit passed Linux CPU CI without requiring the optional image-resizing package for native inputs; lint, formatting, compilation, original inference/GIS and hosted UI smokes passed. All methods use identical native expert-label class totals. All 50 private A/E512 prediction exports preserve CRS, cropped affine, validity and threshold, and their GeoJSON geometries round-trip to source pixels within the existing 0.001-pixel boundary tolerance. Original benchmark/model/config hashes and the blinded annotation ZIP remain unchanged.

On this machine, open `.private/improvement_20261213/index.html` for the 25 saved-region original/A/E512 comparison. Every private prediction is **unverified**; this local gallery and its GeoTIFF/GeoJSON outputs must not be shared before permissions are confirmed. It does not provide weed accuracy or verified treatment prescriptions. Only the existing small crops were read; the massive original orthomosaic was not opened by this follow-up.

```bash
open .private/improvement_20261213/index.html
# Reproduce the optional post-hoc public-data check in a fresh output layout:
python scripts/check_improvement_locked_policy.py
```

The original Streamlit demo launches with `python -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --browser.gatherUsageStats false`. Its original bundled model remains separate from these local research outputs.
