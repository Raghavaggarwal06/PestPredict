# Architecture and implementation map

```mermaid
flowchart LR
  A[Public sample or local upload] --> B[Header / band / disk preflight]
  B --> C[RasterInput: validity and explicit normalization]
  C --> D[Frozen RGB U-Net / MPS or CPU]
  D --> E[Overlap blending / probability and mask]
  E --> F[Local review and threshold adjustment]
  F --> G[Metric area / buffer / merge / clip / exclusions]
  G --> H[Candidate WGS84 GeoJSON]
  I[Independent expert labels] -. future evaluation .-> F
```

Streamlit calls reusable package services; it does not contain training logic. `projects.py` validates interactive jobs and calls `inference.py`. `RasterInput` centralizes alpha/nodata, finite-value masks, band selection and dtype scaling. Large-raster CLI inference uses windowed reads and disk-backed accumulation. `geospatial.py` polygonizes, projects to local metric equal-area coordinates, applies explicit review rules and exports WGS84.

`map_view.py` renders a bounded preview in a self-contained HTML canvas with zoom/pan, keyboard access, layer toggles and zone inspection. It uses no basemap/CDN or external service. Display simplification/feature limits do not alter full-resolution exports. GIS polygonization currently reads a whole one-band mask; the UI pixel limit bounds this cost. It is not an out-of-core vectorizer.

`regions.py` selects private windows without a model; `dhyan_demo.py` freezes selection before inference and creates a separate blinded annotation kit. `dhyan_ui.py` reads saved private outputs only. The private navigation entry requires an explicit local environment flag and is absent by default. No private source paths are rendered by the public UI.

Public sample manifests are a curated allowlist. Raw data, general outputs, uploads, private files and large checkpoints are ignored. The only checkpoint distribution exception is the audited small baseline under `samples/model/`. No cloud storage, aircraft control or vendor mission conversion is part of this architecture.

## Repository responsibilities

PestPredict is a local Python package with a Streamlit review interface and CLI entry points. The app reuses services; it does not train models, reconstruct drone photos into orthomosaics or control aircraft. [TEAM_HANDOFF.md](TEAM_HANDOFF.md) explains the system for an agricultural engineering teammate.

| Path | Responsibility |
|---|---|
| `app/streamlit_app.py` | Thin Streamlit entry point |
| `src/pestpredict/ui.py` | Navigation, public samples, uploads, review controls, downloads and benchmark presentation |
| `projects.py` | Interactive service: header-only preflight, upload/pixel/disk limits, inference dispatch and probability previews |
| `preprocessing.py` | Normalization, class mapping, padding, tile positions and `RasterInput` validity/band handling |
| `datasets.py` | Official split validation, patch preparation and paired image/label augmentation |
| `models.py` | Small U-Net architecture, trusted checkpoint loading and MPS/CPU selection |
| `training.py` | Loss, class weights, AdamW loop, validation checkpoint selection and history/provenance |
| `inference.py` | Array inference for bounded scenes and disk-backed raster inference; overlap blending and progress callbacks |
| `evaluation.py`, `metrics.py` | Full original-scene weed evaluation, pooled confusion counts, fixed vegetation comparison and per-scene reports |
| `visualization.py`, `demo.py` | Display-only previews, overlays, QA panels and rethresholding saved probabilities |
| `geospatial.py` | Polygonization, metric projection, filtering/buffering/merging, clipping/exclusions and WGS84 export |
| `map_view.py` | Self-contained offline HTML canvas, layers, zoom/pan, probability hover and polygon inspection |
| `regions.py` | Prediction-independent bounded sampling and exact georeferenced window crops |
| `dhyan_demo.py`, `dhyan_ui.py` | Private preparation/inference/verification and saved-only local viewing |
| `scripts/` | Download, preparation, training, evaluation, inference, GIS, smoke/browser QA and publication checks |
| `configs/baseline.yaml` | Actual baseline model/training/inference settings |
| `samples/` | Licensed real examples, small frozen checkpoint, actual predictions and synthetic GIS fixtures |
| `results/test/`, `results/unet_rgb/` | Whitelisted original metrics, training history, provenance and plots; other runs remain ignored |
| `tests/`, `.github/workflows/ci.yml` | CPU fixtures, UI service tests and hosted validation |

Python filenames without a directory in the table belong to `src/pestpredict/`. Local inference metadata can reveal original source locations; ignored runs must not be copied wholesale into public documentation.

## Model and preprocessing contract

The baseline is a three-level U-Net with encoder widths 16/32/64, bridge 128, GroupNorm, ReLU, bilinear upsampling and skip connections: 488,739 parameters. Input has shape `[N, 3, H, W]` in RGB order; tiles produce `[N, 3, H, W]` logits for background/crop/weed. Inference saves weed softmax channel 2 and thresholds at 0.5. A five-input architecture can be constructed, but the shipped weight and UI are RGB only.

Original species 2–5 merge into weed=2; crop=1 and background=0 remain. Ignore=255 is excluded from loss/metrics. Integer inputs use dtype maximum (uint8/255, uint16/65,535). Floats need an explicit positive scale; the CLI accepts per-band scales. Display percentile stretches never enter model input. Numerical scaling alone does not establish sensor/radiometric/GSD equivalence.

`RasterInput` excludes nonfinite values. With alpha, coverage alpha takes precedence over colliding RGB nodata=0 tags; opaque individual-zero and all-zero RGB remain valid, while a separate explicit dataset mask still restricts coverage. Without alpha, masks/nodata and the configured black-border heuristic apply. Optional invalid-fill exclusion needs operator confirmation. Alpha cannot be a model band.

Geographic output requires actual CRS and a nonidentity, nondegenerate affine. Public real crops lack this metadata and correctly produce pixel-space results. Geographic crops use `window_transform`, preserving rotation/shear and offsets. Tests compare crop pixels and transforms, including rotated fixtures.

## Training, selection and evaluation

Preparation checks split overlap and complete source-scene coverage before patching. The authors' 104/26/26 spatial groups remain intact. Training uses paired rotations/flips and input intensity gain; inverse-square-root training class frequencies weight cross entropy, with 0.5×weed Dice added. AdamW settings and seed are in the baseline config. Validation loss selects the checkpoint; test labels do not choose it.

Evaluation loads every held-out 600×600 source scene, reconstructs overlapping probabilities and pools binary weed/non-weed confusion counts over valid pixels counted once. It does not average selected demonstration patches. Split hashes and train-scene overlap are checked against checkpoint provenance. This is one-field spatial separation, not independent-field/session evaluation. See the [model card](MODEL_CARD.md) and [evaluation](EVALUATION.md).

## Memory, validity and output contracts

Inference uses 256×256 tiles, 64-pixel overlap and tapered positive blend weights; invalid pixels contribute no weight. Large-raster CLI inference uses windowed reads and two disk-backed float accumulators, then writes probability/mask strips. A maximum-1600-pixel-side display preview is separate. It avoids a full-field GPU tensor/full RGB orthomosaic in RAM, but disk usage and runtime still scale with image size.

Interactive uploads are capped at 200 MiB and 50 million pixels. Disk preflight uses headers before decoding. CLI bypasses that interactive size cap; plan disk/time explicitly. GIS reads the complete one-band mask/probability for vectorization: it is **not** an out-of-core connected-component/vectorization system.

| Artifact | Contract |
|---|---|
| Probability | Valid values in [0,1]; geographic TIFF nodata=-9999; pixel-space `.npy` invalid values NaN |
| Binary mask | 0=not flagged, 1=model-positive, 255=invalid; geographic TIFF retains source CRS/affine |
| Preview/overlay | Bounded display only, not full-resolution labels or geographic geometry |
| `prediction.json` | Model SHA256, bands/scaling, threshold, source grid, device and validity/positive counts |
| GeoJSON/summary | WGS84 geometry, metric areas, review settings and provenance; not machine instructions |

General app jobs go under ignored `results/demo/`. Rethresholding reads probabilities and makes a new mask/overlay; it does not fit a model or alter benchmark evidence.

## Geographic operations and display

Polygonization traces connected valid positive pixels using the source affine. Geometry is projected to a local WGS84 Lambert azimuthal equal-area CRS for square metres and metre distances. Components are filtered, optionally buffered and optionally merged by gap closing (dilation then erosion by half the selected gap). Results are clipped to valid coverage intersected with a supplied boundary minus exclusions. Supplied GeoJSON must be WGS84 without a legacy `crs` member. Regional/antimeridian extents are rejected.

Filtering happens before buffering/clipping, so smaller final fragments can remain. GeoJSON uses WGS84 longitude/latitude and `operator_approved=false`. CLI users should supply prediction metadata for model/threshold provenance; a mask alone cannot establish those facts. Synthetic reference geometry is explicitly identified when used in the app. There are no swath, dose, drift or machine-control calculations.

Map polygons are transformed into preview pixel coordinates. Only the first 1,000 display features are shown with simplified preview outlines; full-resolution exports are untouched. No external basemap/CDN, cloud storage, token or paid service is required. This viewer is not surveyed positioning validation or an aircraft mission planner.

## Private path and publication boundary

`regions.py` samples bounded windows independently of predictions. `dhyan_demo.py` writes selection before loading weights, crops exact transforms, creates a blinded blank kit, runs frozen RGB inference and verifies spatial/threshold outputs. Its 25-region pilot has no weed ground truth or measured Indiana accuracy. Original source images remain unchanged.

`dhyan_ui.py` reads saved `.private/dhyan_demo/` artifacts; changing region never invokes a model or opens the source orthomosaic. `PESTPREDICT_PRIVATE_REVIEW=1` reveals it locally. This flag is not authentication or permission and must not be enabled for public hosting. Missing private files are expected in a clone.

`.gitignore` excludes private/raw/processed data, uploads, general outputs, environments, secrets and general checkpoints. `samples/manifest.json` fingerprints curated binaries. `check_public_assets.py` audits tracked/staged paths, size, recognized private markers/credentials and fingerprints; use it alongside manual staged-file inspection. Original licensing remains undecided; curated real data retain CC BY 4.0 attribution.
