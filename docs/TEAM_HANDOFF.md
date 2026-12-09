# Team handoff for Aryan Sharma

This guide is written for an agricultural engineering teammate joining PestPredict.AI. Start here, then use the [development guide](DEVELOPMENT_GUIDE.md) for commands. The product handoff began on December 2; the research update below was checked on December 9, 2026. The repository is a working research prototype, not a validated spraying system.

For browser-only use, open the [live free teammate app](https://pestpredict-team-demo.onrender.com/). The model identifies potential weeds already visible in an image. “Prediction” means estimating a pixel's class; it does not mean forecasting future weed emergence or growth. See [deployment and live checks](DEPLOYMENT.md).

## December 9 research result: better on the original field, poor transfer

Three new RGB U-Nets were trained and evaluated. B reaches **85.35% weed F1** and combined-data replay C2 reaches **85.39%** on the same original 26-scene maize test, versus **81.57%** for the unchanged baseline. On all 201 labeled images from an entirely unseen CoFly cotton field, their F1 scores are only **1.89% B / 1.72% C2**, versus **1.76% baseline**. The combined-from-scratch model C achieves **81.75% / 1.63%** on the two sources. These are separate results, not a replacement for the original benchmark.

All five WeedMap RGB maps overlap, so all 557 valid tiles are training data, never a nominal independent map holdout. CoFly supplies no separate crop/soil ground truth and is binary evaluation only. All candidates failed the promotion gate: the original remains the application default, and no new model was deployed. Sannidhi's SegFormer test improvement remains unverified because the pushed evidence is validation and its weights/test export were unavailable.

Start with [the measured comparison](MODEL_COMPARISON.md), [training commands](MULTI_DATASET_TRAINING.md) and [dataset integration](DATASET_INTEGRATION.md). Research changes are on **`feature/multi-dataset-model`** in [PR #7](https://github.com/Raghavaggarwal06/PestPredict/pull/7); use that branch to reproduce this study. The product-only clone command below remains suitable for the existing public demo. New weights, raw data and the six comparison images are intentionally absent from a clone; public evidence includes logs, numeric metrics, manifests, checksums and loss curves.

The next useful experiment is expert labeling of the 25 existing private corn regions, with permission and without showing predictions. Keep that field out of adaptation. Corn identity or row geometry does not establish pixel labels, and these results do not establish Indiana or soybean accuracy.

## What we have built

PestPredict takes an agricultural image, predicts which pixels may depict weeds, lets a person inspect the result and, when the image has real geographic metadata, converts selected pixels into candidate treatment polygons. The product hypothesis is that a previously trained model can reduce repeated per-field classification setup. We have not measured operator savings, chemical reduction, customer demand or superiority to a commercial product.

The working Streamlit application has Dashboard, Field Analysis, Interactive Map, Treatment Zones, Model Evaluation and Research/About pages. It can run the existing RGB model, show probabilities and overlays, change a review threshold without retraining, filter/buffer/merge geographic regions, apply supplied boundaries and no-treatment areas, and download candidate GeoJSON. A separate private page reads already processed collaborator regions; it is hidden by default.

The public checkout includes source, configuration, tests, CPU CI, a small frozen model, three licensed real UAV scenes, reference masks, saved outputs and synthetic GIS fixtures. It does **not** include the full training archive or any private collaborator images, locations or derived outputs. [Project progress](PROJECT_PROGRESS.md) distinguishes delivered work from unfinished work.

## First successful run

Until [PR #1](https://github.com/Raghavaggarwal06/PestPredict/pull/1) is merged, clone the product branch explicitly: the initial `main` branch contains the privacy/licensing policy only.

```bash
git clone --branch feature/competition-ready-mvp --single-branch https://github.com/Raghavaggarwal06/PestPredict.git
cd PestPredict
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[demo,test]'
python scripts/smoke_test.py
python -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 \
  --server.port 8501 --server.headless true --browser.gatherUsageStats false
```

Open `http://127.0.0.1:8501`. On Linux with Python 3.12, use `python3.12` for the environment command. Windows activation, dependency checks and troubleshooting are in the [development guide](DEVELOPMENT_GUIDE.md). Apple Silicon can use MPS; other supported computers can use CPU. CUDA selection is not implemented. No private data, paid account, model training or dataset download is needed for this first run.

Try these two distinct demonstrations:

1. On Dashboard, open a real sample and click **Run automatic analysis**. Compare original imagery, the red model overlay and the probability heatmap. Model Evaluation shows existing benchmark evidence and an intentionally difficult early-season example.
2. Open **Synthetic GIS sandbox**, then Treatment Zones. The actual model predicts no positive pixels on this geometric fixture at 0.5. Choose **Synthetic reference mask (GIS test only)** to exercise four nonempty regions and export. Say explicitly that this tests geographic mechanics, not weed-detection accuracy.

See the [demo script](DEMO_SCRIPT.md), [judge Q&A](JUDGE_QA.md) and [public-safe screenshots](../README.md).

## What enters and leaves the model

The shipped model takes **red, green and blue** values in that order. An image is stored as a grid; each location has three input numbers. Alpha/transparency is a coverage indicator and never a fourth model input. The underlying code can construct a five-band model, but no validated multispectral model is shipped.

Inputs may be RGB PNG/JPEG or suitable TIFFs. Original WeedsGalore sensor channels are 16-bit: divide by 65,535. An 8-bit RGB image is divided by 255. Floating-point imagery needs an explicitly verified divisor. Those operations make numerical ranges consistent; they do not calibrate different cameras, sunlight, ground resolution or orthomosaic processing. The brighter display preview is stretched separately and is not fed into the model.

Training labels distinguish background/soil=0, maize/crop=1 and weed=2. Four original weed-species classes are merged into the last category. The model therefore does **not** identify weed species, herbicide resistance or treatment dose.

For each image tile, the model produces three scores per pixel, converted to three softmax values. The current inference output retains the weed value and flags a valid pixel when that value is **at least 0.5**. Softmax is not calibrated confidence: a displayed value of 0.9 has not been shown to mean a 90% chance of being correct on a new farm.

| Saved output | Meaning |
|---|---|
| `original_preview.png`, `overlay.png` | Bounded display images; overlay marks predicted positives |
| `weed_probability.tif` or `.npy` | Weed softmax values; TIFF retains actual geographic metadata when available |
| `weed_mask.tif` or `.png` | Binary decision: 0=not flagged, 1=flagged, 255=invalid/outside coverage |
| `prediction.json` | Source/model identity, input bands, normalization, threshold, dimensions, validity and device |
| `candidate_zones.geojson`, summary JSON | Review polygons, metric areas, settings and provenance when real geography exists |

The binary output is not the three-class training mask: do not interpret mask value 1 as crop. [Architecture](ARCHITECTURE.md) maps each output to its implementation.

## How the original shipped ML pipeline works

Training means adjusting model weights using images with reference labels. Inference means using those saved weights on an image; the app performs inference, not training.

1. The preparation script reads the authors' spatial split lists **before** producing smaller patches. There are 104 training, 26 validation and 26 test source scenes, all from one German maize field. Repeat observations of the same locations are kept together. Shared acquisition dates and field conditions remain across splits.
2. Each 600×600 scene becomes nine padded 256×256 patches. Padding is ignored in the loss. Rotations/flips are applied identically to images and labels; intensity gain changes only the image.
3. A small U-Net learns spatial appearance and context. It compresses the image through three encoder levels, then reconstructs detail through a decoder with skip connections. This is a from-scratch model, not a downloaded agricultural foundation model.
4. Training uses weighted cross entropy plus a weed Dice term, AdamW, seed 42, batch size 4 and at most 20 epochs. The lowest validation loss selected epoch 19. The fixed test threshold is 0.5.
5. Evaluation reconstructs predictions for every original held-out scene with overlapping tiles and counts each valid source pixel once. Nearby training patches must never be shuffled into the test set.

Changing a review threshold in the app changes displayed/exported candidates; it does not improve or replace the published benchmark. Do not choose a new threshold by looking at the final test labels. Exact commands and reproduction limits are in [DEVELOPMENT_GUIDE.md](DEVELOPMENT_GUIDE.md).

## What the measured scores mean

These are **weed-pixel** metrics on 26 held-out scenes from **ONE German maize field**, not independent Indiana fields. They do not count individual weeds, identify species, establish spray-hit accuracy or validate geographic positioning.

| Metric | Existing result | Agricultural interpretation |
|---|---:|---|
| Precision | **76.33%** | Of pixels flagged as weed, about 76 out of 100 match reference weed labels; the rest are false alarms |
| Recall | **87.58%** | Of reference weed pixels, about 88 out of 100 were found; the remainder were missed |
| F1 | **81.57%** | A combined measure that falls when either false alarms or misses increase |
| IoU | **68.87%** | Overlap between predicted weed area and reference weed area, divided by their combined area |

The rounded explanations describe pooled pixel counts, not expected performance in your field. Actual counts: 435,473 true-positive, 135,061 false-positive, 61,763 missed-weed and 8,727,703 true-negative pixels. See [immutable numerical evidence](../results/test/metrics.json) and [evaluation report](EVALUATION.md). Early weeds can perform much worse than the pooled score. The historical baseline uses one seeded training run. Each new recipe also uses one seed; the external test contains one correlated cotton-field flight, not a field-level uncertainty study.

A false positive could include crop, residue or soil. A false negative means a labeled weed pixel was missed. Whether either error is agronomically acceptable depends on crop stage, weed size, treatment consequences and operator requirements; model scores alone cannot decide that policy.

## From image pixels to geographic treatment candidates

A georeferenced raster has a **CRS**, defining how coordinates relate to Earth, and an **affine transform**, locating its pixels. We preserve both. Cropping uses the source window's transform, so the top-left pixel of a crop does not accidentally move to the original image origin. Alpha/nodata handling excludes missing coverage while preserving opaque RGB pixels whose channels equal zero.

GIS processing then:

1. Traces connected model-positive pixels into polygon outlines in source coordinates.
2. Converts geometry to a local equal-area projection so area is in square metres and distances are in metres, even if the input CRS uses degrees or feet.
3. Removes connected components below an explicit minimum area, optionally buffers them and optionally closes gaps using dilation followed by erosion with half the selected gap distance.
4. Clips to valid coverage, a supplied field boundary and supplied no-treatment exclusions. Filtering is before buffering/clipping, so small clipped fragments can remain afterward.
5. Exports WGS84 **longitude, latitude** GeoJSON with areas, threshold/model provenance and `operator_approved=false`.

Predicted weed coverage and candidate treatment coverage are different: filtering can decrease area; buffers/merging can increase it; clipping/exclusions can decrease it. Candidate coverage is measured against eligible valid imagery, which may include headlands if no authoritative field boundary is supplied. It is not a chemical-use reduction measurement.

Images without a CRS/affine remain in pixel space; the system does not invent GPS. A coordinate-preserving export is not proof of surveyed positional accuracy. Our generic GeoJSON is **not a verified DJI Agras/Hylio mission or approved application prescription**. There are no chemical rates, autonomous flight commands, swath constraints or drift calculations.

## Datasets and the private Dhyan integration

WeedsGalore provides the real labeled data used for the existing model and measured benchmark. The public samples are adapted under CC BY 4.0 with attribution; they are examples from the already used test split, not additional independent tests. [Dataset guide](DATASETS.md) explains downloads and rights.

Dr. Dhyan's separately sourced **DJI M3M** imagery was integrated locally using **25 sampled 512×512 RGB regions**. A seeded 5×5 spatial grid and RGB appearance criteria selected regions before loading model outputs. Green appearance was a sampling proxy, not a weed label. The original frozen model, threshold 0.5 and exact crop transforms were used. Saved probability/mask rasters, overlays and georeferenced candidate treatment zones exist locally. The page reads those small saved artifacts rather than processing the massive orthomosaic again.

There is **no verified weed ground truth, no measured Indiana accuracy and no confirmed public-sharing/competition-display permission**. The provider has now reported corn/maize through the project owner. This helps interpretation, but planting rows are not a substitute for per-pixel expert labels. A separate blinded kit has 25 original image regions, validity masks and blank templates, without predictions or geographic files. Values 255 and 254 mean unannotated and outside coverage—not background.

These private files are absent from a clone. Arrange any authorized access directly with the data owner/project owner; no transfer or upload is automatic. The local page requires `PESTPREDICT_PRIVATE_REVIEW=1` and saved artifacts. Do not enable it on a public host or show it in the competition while permission remains unconfirmed. See [private-demo policy](DHYAN_DEMO.md).

## Where Aryan can contribute most

| Work | Concrete contribution | Evidence to keep |
|---|---|---|
| Crop/weed interpretation | Confirm crop, growth stages and weeds actually present; flag ambiguous/occluded plants | Expert notes and class definitions; do not guess species from model colors |
| Annotation protocol | Label background, crop, weed and uncertain areas without seeing predictions; arrange second review | Completed one-channel masks, reviewer log and disagreement notes, kept private |
| Independent validation | Plan separate fields/flights and lock test groups before adaptation | Field/session grouping, label protocol, missed-weed size and error summaries |
| Geographic validation | Compare candidate placement to trusted ground checkpoints and boundaries | Position-error measurements, CRS/GSD and processing-chain records |
| Operator workflow | Observe review steps, acceptable misses/false alarms and exclusion requirements | Measured time-to-review and documented operational constraints |
| Equipment integration | Obtain exact supported schemas and perform supervised offline import checks | Firmware/software versions, schema reference and actual import results |

For annotation, use 0=background, 1=crop, 2=weed, 3=uncertain; preserve 254=outside coverage and 255=unfinished. Exclude 3/254/255 from future accuracy calculations and require completed expert review. Do not resize masks, use JPEG labels, turn green thresholds into ground truth, fine-tune on model predictions or select test images because the model looks good. A private-label evaluator/importer is still future work.

The December 6 competition plan was to prioritize rehearsing the public demo, checking Aryan's browser/laptop, obtaining the provider's permission and preparing an expert annotation protocol for the provider-reported corn crop. The subsequent December 9 cotton-field test now supplies negative transfer evidence; Indiana field validation and aircraft integration remain unfinished. [Roadmap](ROADMAP.md) lists the longer path.

## Glossary

| Term | Plain meaning |
|---|---|
| Pixel / raster | One image cell / an image stored as a grid of cells |
| Band / RGB / multispectral | A measured color or wavelength channel; red/green/blue; extra wavelength channels such as near-infrared |
| Orthomosaic | Many aerial photos stitched and geometrically corrected into one image; not automatically weed-labeled |
| Ground truth / annotation | A reviewed reference label used to judge or train predictions; it can still contain expert disagreement |
| Segmentation / mask | Assigning a class to each pixel / the grid storing those assignments |
| U-Net / weights / checkpoint | The segmentation network design / learned numbers / a saved model and its configuration |
| Tile / batch / epoch | A small image patch / patches processed together / one pass through training data |
| Training / validation / test | Learn weights / choose settings and checkpoint / final reserved measurement |
| Leakage / domain shift | Test information influencing development / imagery conditions differing from training |
| Inference / threshold | Running a saved model / the cutoff used to flag its output |
| Softmax / calibration | Scores scaled across classes / checking that probability values match observed correctness |
| False positive / false negative | An incorrect weed flag / a missed reference weed pixel |
| CRS / affine / GSD | Coordinate reference system / pixel-to-map transform / ground distance represented by a pixel |
| Nodata / alpha | Missing or invalid coverage / a transparency/coverage channel |
| Polygon / GeoJSON | An outlined geographic area / a standard file format for geographic features |
| Buffer / clipping / exclusion | Expanding an outline / trimming to a boundary / removing an area from eligibility |
| Candidate zone / prescription | A region needing review / an operational plan with verified machine and agronomic requirements; the latter is not implemented |
| MPS / CPU / CI | Apple GPU backend / general processor / automated checks run on GitHub |
| Git branch / pull request | A versioned line of development / a proposed change for teammate review |

Original code/model licensing remains [undecided](../LICENSE_STATUS.md); third-party data keep their own rights. No project or dataset author endorsement is inferred.
