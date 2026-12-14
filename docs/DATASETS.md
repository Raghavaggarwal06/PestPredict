# Datasets, labels and access

## December 13 existing-label follow-up

The source-role table and December 9 sections below describe earlier study snapshots. The [current follow-up](EXISTING_LABEL_IMPROVEMENT.md) preserves WeedsGalore 104/26/26, adds WE3DS published expert labels, retires Carrot-Weed 39 and LCAS-carrots 20 into training, and uses CoFly 113/23/36 with 29 buffered exclusions. CoFly negative pixels supervise combined crop-or-soil probability; they do not invent crop/soil masks.

WE3DS has 2,568 official RGB-D images and 19 indexed IDs (void, soil, seven crop and ten weed species). Only 811 RGB/mask pairs are extracted: 492 training and 63 validation images from 2020, with 380 buffer exclusions, and 256 date/hash-sampled test images from the complete withheld 2021 campaign. Camera is XIMEA MC023CG-SY/SonyIMX174, genuine RGB 1600×1144, nominal 0.4 mm/pixel with varying heights. The two acquisition sites are separated but share one Austrian experimental farm. This is ground-camera/site evidence, not independent-farm or Indiana aerial accuracy. [Official CC BY 4.0 release](https://zenodo.org/records/7457983).

Selected members have CRC/size/SHA256 checks; full-archive MD5 is explicitly not claimed for selective streamed download. Source GPS metadata stays ignored. New checkpoints and all raw/private imagery remain local. The native WeedMap collection test is retrospective and may overlap PhenoBench's training site; prior D trained on WeedMap and cannot use it as a test. [All measured outcomes and failures](EXISTING_LABEL_RESULTS.md).

This is the practical access guide for a new teammate. Detailed research remains in [DATASET_AUDIT.md](DATASET_AUDIT.md), [DATASET_DECISIONS.md](DATASET_DECISIONS.md) and [DATA_CARD.md](DATA_CARD.md). Private field identifiers, original filenames, geographic coordinates and source paths are intentionally omitted.

| Collection | Used for | Available in a clone? | Labels and rights |
|---|---|---|---|
| WeedsGalore original labeled scenes | Actual baseline training, validation and full-test evaluation | Three curated scenes only; full labeled archive is a separate download | Pixel labels; data CC BY 4.0 with attribution |
| WeedsGalore full orthomosaic | Historical local large-raster/GIS demonstration; not independent evaluation | No | Unlabeled; same German field; no orthomosaic accuracy established |
| Original synthetic GIS sandbox | Geographic mechanics and automated fixtures | Yes | Code-generated reference shapes, not observations or ML validation; original licensing status applies |
| Dhyan DJI M3M collection | Local audit and saved-region frozen-model inference | No | No verified weed reference labels; public sharing/display permissions unconfirmed |
| WeedMap RedEdge | B/C study: all 557 valid RGB tiles train C/C2; overlapping maps kept together | Numeric manifests only | Verified crop/weed/background annotations; noncommercial dataset record and software-license scope conflict; no new weights redistributed |
| CoFly-WeedDB | All 201 expert-masked images are independent-source binary evaluation only; 165 unmasked images unused | Numeric/redacted-ID evidence only | CC BY 4.0 metadata; nonweed combines cotton and soil; no invented crop labels |
| Other researched datasets | Literature/access/license review only | No | Sources outside this study are not silently combined |

## WeedsGalore

The source has 156 real UAV scenes, each 600×600, across four 2023 dates in **one German maize field**. Five aligned monochrome sensor channels are available: R, G, B, NIR and RE. Our trained baseline uses R/G/B only. Semantic values are background=0, maize=1 and four weed species=2–5; the pipeline merges 2–5 into weed=2 and uses ignore=255. Original uint16 bands are divided by 65,535.

The authors' spatial lists give 104 training, 26 validation and 26 test scenes. Preparation preserves those lists before creating 256×256 patches (936/234/234). Repeat ground locations are grouped, but field conditions and acquisition dates are shared. This prevents random tile leakage while still falling short of independent-field validation.

Three attributed test scenes, their legitimate masks, display previews and actual model outputs are bundled in [samples/](../samples/README.md). They are nongeoreferenced pixel-space crops. Do not assign GPS from approximate paper locations. They illustrate the existing benchmark; they are not an additional test set for model selection.

To obtain all labeled scenes, run `python scripts/download_data.py` from the repository root. It downloads approximately 321 MiB from the official GFZ host into ignored `data/raw/`, checks a fixed SHA256 and safely extracts the archive. At least 2 GB free is required. This is optional for the public demo and was not downloaded again during this handoff. The [development guide](DEVELOPMENT_GUIDE.md) gives preparation and evaluation commands.

The full orthomosaic is separate and unnecessary for teammate onboarding. A historical bounded download/large-field run is documented in [EVALUATION.md](EVALUATION.md); local outputs and coordinates are not bundled. Do not download the full orthomosaic archive as part of ordinary setup.

Primary source: [GFZ WeedsGalore](https://github.com/GFZ/weedsgalore), [data rights](https://doidata.gfz.de/weedsgalore_e_celikkan_2024/README.md), [paper](https://arxiv.org/abs/2502.13103). The data's CC BY 4.0 terms are distinct from upstream code licensing and this project's undecided original-code/model licensing. Full attribution and changes are in [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).

## Additional sources: completed December 9 study

Both WeedMap and CoFly were downloaded from official sources, integrity-checked and inspected. [DATASET_INTEGRATION.md](DATASET_INTEGRATION.md) documents the actual counts, unusual WeedMap crop encoding, inverted coverage masks, RGB alignment, overlap audit and rights. [MULTI_DATASET_TRAINING.md](MULTI_DATASET_TRAINING.md) gives acquisition/training/evaluation commands. Raw archives remain ignored under `data/raw/`; none were copied into public assets.

All WeedMap maps stay together in training, so they cannot supply an independent RGB test. CoFly's complete labeled field is held out from training and validation, but it tests weed versus nonweed only. All independent-field F1 scores were below 2%; [results](MODEL_COMPARISON.md). New weights remain local at `results/multidata_B_v1/best.pt`, `results/multidata_C_v1/best.pt` and `results/multidata_C2_v1/best.pt`; [locked fingerprints](../research/multidata/locked_models.json). No public download of these weights or model promotion is implied. The original bundled model remains the default.

## Dhyan's private imagery

The provider's DJI M3M collection includes RGB/multispectral imagery and georeferenced processed products. The crop is provider-reported **corn/maize**, according to the clarification relayed by the project owner. That identity report is separate from pixel labels. Radiometric equivalence and band registration still require checks. Extra bands are not interchangeable with RGB, and the current checkpoint cannot accept them as extra inputs.

The completed local integration sampled **25 RGB regions of 512×512 pixels** from a georeferenced orthomosaic. A seeded 5×5 grid, valid-coverage screening and cycling RGB green-appearance/background-brightness targets were used independently of model predictions. This is an appearance-stratified pilot, not a statistically random estimate of whole-field prevalence. Green appearance is never a weed label.

The frozen original U-Net ran at threshold **0.5**. Saved RGB, probability maps, masks, overlays and geographic candidate polygons exist locally, with exact window CRS/affine and verification metadata. Originals were preserved; full-field imagery was not loaded into RAM. The saved-only private page loads those regions efficiently.

No verified weed/crop/background ground truth exists. Therefore there is **no measured Indiana accuracy**, no new benchmark and no basis for claiming improved performance. No private image, prediction image, metadata manifest or coordinate file is in GitHub. Public-sharing, competition-display and commercialization rights remain unconfirmed. See [audit summary](DHYAN_DATA_AUDIT.md) and [demo access policy](DHYAN_DEMO.md).

Corn row geometry is a useful expert cue, not an automatic labeling rule. Weeds can occur between or within rows; uncertain vegetation and image artifacts require review. Neither a green threshold nor a row/non-row rule has been adopted as verified ground truth or as training labels.

A separate private blinded kit contains 25 originals, validity masks, blank one-channel annotation masks and a review log. Annotation classes: 0 background/soil/residue, 1 crop, 2 weed, 3 uncertain. Reserved values: 254 outside valid imagery and 255 unannotated. Blank templates are not all-background labels. Expert work must be permissioned, remain blind to predictions, preserve pixel alignment and exclude 3/254/255 from future scoring. No completed-label import/evaluation workflow has been implemented yet.

Git cannot restore this private data. Authorized access must be arranged separately with the provider/project owner; no automatic upload or transfer is offered. The public app operates fully without it.

## Checkpoints and reproducibility

The public bundle includes the approximately 1.9 MB original project-trained RGB checkpoint at `samples/model/unet_rgb.pt`; no external checkpoint download is needed. SHA256: `98a30904d5ce0a00cb0acfec768616707ed200604d758c440c2de63301de88cd`. It matches the saved full-test result's model identifier. General new checkpoints are ignored. Original weight licensing remains [undecided](../LICENSE_STATUS.md); no new third-party weight has been added for this handoff.

The clone includes original metrics, run provenance and training history. Full training data, prepared patches, the original local training-output checkpoint path and complete qualitative/large-field/private run directories are omitted. Reevaluate the bundled weight with the downloaded labeled scenes to verify the benchmark; train into new directories to reproduce the procedure. Hardware/library differences mean a new training run is not promised to match scores bit-for-bit.

## AgriGuard expansion — December 13, 2026

The [complete survey audit](WEED_DATASET_MASTER_AUDIT.md) covers67 supplied references, including one explicit duplicate, plus41 current aggregate members and a separately marked blocked rice fallback. The machine-readable CSV contains 109 reference rows; these are not109 independent datasets/farms. All requested metadata attributes include explicit unknowns, task/rights limitations and audit depth.

The executed training mixture adds300 seeded, date-balanced PhenoBench official-train RGB/semantic pairs to 104 original WG training scenes and557 valid WeedMap tiles. All 16 native 256 px patches per new PhenoBench image are cached. Public PhenoBench validation/test views are unused; its public labeled views share a field. Two independent LCAS fields (20 images each) provide ground-camera validation, and the 39-image Carrot-Weed collection is an entirely held-out ground-camera test. CoFly remains a previously inspected aerial diagnostic, not a newly blind test. Exact field roles, duplicate checks, normalization, native-resolution evaluation and source weighting are in the [selection](DATASET_SELECTION_STRATEGY.md) and [training](MULTI_SOURCE_TRAINING.md) documents.

New research data remain in ignored local caches. PhenoBench's current website says CC BY-SA4.0 while its inspected archive README says CC BY-NC-SA4.0; the stricter noncommercial restriction is retained. LCAS is CC BY-NC-SA3.0; Carrot-Weed author terms are noncommercial. CWFID was acquired then excluded because its red/NIR/red array is not genuine RGB. The rice archive could not be downloaded from normal official routes (403); there are no rice metrics. No unverified masks, boxes, private imagery or green-appearance heuristics became labels.

No raw dataset, new trained checkpoint or precise field coordinate is redistributed. See [results](MODEL_BENCHMARKS.md) and [commercial/deployment decision](MODEL_DEPLOYMENT_DECISION.md) before using any research model. Original data and own code/weight licensing decisions remain unchanged.
