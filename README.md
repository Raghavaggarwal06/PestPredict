# AgriGuard (formerly PestPredict.AI)

**Automatic UAV weed segmentation. Geographic candidates. Human review.**

**[Open the free teammate demo](https://pestpredict-team-demo.onrender.com/)** — no local installation required. The current model identifies potential weeds already visible in an image; it does **not** forecast future weed emergence or growth. In ML, “prediction” here means a pixel classification.

A Purdue-affiliated student startup research project exploring local precision-agriculture workflows. Purdue affiliation does not imply formal institutional endorsement. **Research prototype — not validated for autonomous spraying.**

![Actual working public-safe dashboard](docs/images/dashboard.png)

*Real screenshot from the running application. Imagery: WeedsGalore / Celikkan et al., CC BY 4.0. No private collaborator imagery is shown.*

More actual screenshots: [live analysis](docs/images/analysis.png) · [evaluation and errors](docs/images/evaluation.png) · [explicitly synthetic GIS exercise](docs/images/gis.png).

## Joining the team

**Aryan: start with [TEAM_HANDOFF.md](docs/TEAM_HANDOFF.md).** It explains the ML/GIS workflow, metrics, annotation protocol and agricultural engineering contributions in plain language, including a glossary.

| Guide | Use it for |
|---|---|
| [Team handoff](docs/TEAM_HANDOFF.md) | Understand what works, what outputs mean and how to contribute |
| [Project progress](docs/PROJECT_PROGRESS.md) | Delivered features, current model-study results and next validation work |
| [Architecture](docs/ARCHITECTURE.md) | Module map, data flow, model/geometry contracts and processing limits |
| [Datasets](docs/DATASETS.md) | Public versus private data, labels, rights, downloads and checkpoint access |
| [Development guide](docs/DEVELOPMENT_GUIDE.md) | Mac/Linux and Windows setup, CLI, full benchmark reproduction, tests and safe contribution |

The product is on **`feature/competition-ready-mvp`** in [PR #1](https://github.com/Raghavaggarwal06/PestPredict/pull/1). Until that PR is merged, default `main` contains only the initial privacy/licensing policy. Clone the product branch explicitly with the command below.

## Run the public demo

The [live teammate app](https://pestpredict-team-demo.onrender.com/) is deployed on Render's free service. Allow time for it to wake after inactivity. It accepts public/authorized small images up to 20 MiB and 360,000 pixels, with temporary session files and no private collaborator dataset. [Deployment and verification](docs/DEPLOYMENT.md). Local commands below run on your own computer.

Native Python 3.13 on Apple Silicon is the recommended local environment; CPU tests also run in CI. The bundled small model and attributed scenes let you demonstrate inference without a dataset download, cloud service or new training run.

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

Open **http://127.0.0.1:8501**. If that port is already occupied, use an available port. Device auto-selection chooses MPS when accessible, otherwise CPU. No CUDA setup is required. [Quick start and troubleshooting](docs/QUICK_START.md).

Linux Python 3.12 CPU is also tested: use `python3.12` in the environment command. [Windows PowerShell instructions](docs/DEVELOPMENT_GUIDE.md) are provided but have not been locally tested. Run `python -m pip check` to verify the installed dependencies.

## What works

- Dashboard and sample projects; automatic trained-model analysis without positive/negative training clicks.
- RGB/GeoTIFF upload, band/scaling validation, actual window progress and bounded interactive jobs.
- Original/overlay comparison, probability heatmap and threshold adjustment from saved probabilities.
- Offline map preview with zoom/pan, keyboard controls, layer toggles and candidate inspection.
- Metric area filtering, zero-default treatment buffers, explicit gap merging, supplied boundary clipping and no-treatment exclusions.
- Candidate WGS84 GeoJSON, masks, probability rasters and provenance/area reports.
- Full-test evaluation, confusion counts and visible false positives/missed-weed examples.
- Private saved-region review hidden by default; no private imagery or coordinates in this repository.

Predicted weed pixels, candidate treatment coverage and operator-approved prescriptions are distinct. **The last is not implemented.** No spraying execution, herbicide dose, or validated DJI/Hylio mission exporter is provided.

## Multi-dataset ML study · December 9

The separate **`feature/multi-dataset-model`** research branch trains and evaluates new compact RGB U-Nets while preserving the original model and reported benchmark. It adds verified WeedMap crop/weed labels to training and reserves all 201 labeled CoFly cotton-field images for independent binary evaluation. An image-overlap audit rejected WeedMap's nominal map holdout; all five overlapping RGB maps stay together in training. No crop/soil labels were invented for CoFly, and no private Dhyan imagery was used.

**Measured outcome:** original-field weed F1 improved from 81.57% to 85.35% (B) / 85.39% (C2). On the independent cotton field, all four models remained below 2% weed F1. Adding WeedMap did not demonstrate better generalization. All new candidates failed the promotion gate; the application default stays unchanged.

[Measured model comparison](docs/MODEL_COMPARISON.md) · [Training/reproduction](docs/MULTI_DATASET_TRAINING.md) · [Dataset integration and rights](docs/DATASET_INTEGRATION.md). Numerical results are separate from the historical dashboard benchmark. New weights remain local, and this branch does not automatically update the live Render service or promote a new default. Local candidate selection requires the original-field and independent-field gate plus an exact checkpoint fingerprint; hosted mode exposes only the original model.

## AgriGuard dataset expansion · December 13

The new **`feature/agriguard-dataset-expansion`** branch audits every entry in the pinned weed-data survey and its current aggregate collection, adds strict field-grouped RGB loaders, and executes a three-source U-Net/pretrained-encoder study. It preserves the original model and benchmarks. Fresh ground-camera tests and previously inspected aerial diagnostics are reported separately; no Indiana accuracy or universal weed-detection claim is implied.

[Dataset master audit and109-row catalog](docs/WEED_DATASET_MASTER_AUDIT.md) · [Selection and held-out fields](docs/DATASET_SELECTION_STRATEGY.md) · [Training commands](docs/MULTI_SOURCE_TRAINING.md) · [Measured benchmarks](docs/MODEL_BENCHMARKS.md) · [Generalization and failures](docs/GENERALIZATION_EVALUATION.md) · [Deployment decision](docs/MODEL_DEPLOYMENT_DECISION.md).

**Executed outcome:** the validation-selected augmentation model scored **1.47% weed F1 on the fresh Carrot-Weed ground collection**, versus **10.56%** for the existing WG-only model. Its **2.30%** F1 on the previously inspected CoFly aerial diagnostic is still a severe failure. No useful generalization improvement or deployment readiness was established. All failures and crop false positives are retained in the linked reports.

Raw datasets, collaborator imagery, coordinates and new weights remain outside Git. PhenoBench's archive/site license conflict and other noncommercial terms require restriction of the experimental artifacts. The research branch does not deploy to Render or change the public model menu.

## Improving with existing labels · December 13 follow-up

The **`feature/agriguard-existing-labels`** study reuses published expert labels without waiting for a new agronomist. It preserves the original 104/26/26-scene corn split, adds buffered spatial splits and a reserved WE3DS 2021 acquisition site, and tests image scale, 512-pixel context, mirror averaging and fixed corn ensembles. Previously inspected Carrot-Weed/LCAS carrots are explicitly retired from their earlier holdout roles and used for transfer training.

**Measured corn result:** the validation-selected fixed ensemble reaches **86.54% weed F1 / 76.27% IoU**, compared with **85.35% / 74.45%** for the previous corn-only research model. It has **85,419 false-positive pixels and 52,836 missed-weed pixels** on the same 26 held-out scenes. This remains a retrospective, within-one-field result. The original bundled benchmark remains separately reported.

**Transfer result:** the validation-selected mixed-source model reaches **65.66% weed F1** on the reserved WE3DS 2021 ground-camera site, versus **27.43%** for the existing corn-only model. Crop→weed FP remains **13.02%**, and both mixed-source candidates fail the full validation constraints. The fixed native-input aerial collection diagnostic regresses (**33.30% vs 50.00%**); a separately marked post-hoc replay checks the already-locked GSD preprocessing. These are research findings, not Indiana/private-field accuracy or a model promotion.

[Methods and exact commands](docs/EXISTING_LABEL_IMPROVEMENT.md) · [Complete results, crop harm and failures](docs/EXISTING_LABEL_RESULTS.md) · [Frozen protocol](research/improvement/protocol.json). The broader model is evaluated separately on published labels; no accuracy is assigned to Dhyan's unlabeled imagery. New checkpoints and private saved-crop previews stay local, and this research does not automatically update the public application.

## Financial calculators

**Redesigned, live and verified December 6, 2026:** open [the existing Render website](https://pestpredict-team-demo.onrender.com/) and choose **Farmer Savings** or **Operator Economics**. The deployed runtime is `dc450db` from `feature/competition-ready-mvp`, integrated through PRs #4 and #5; [live verification details](docs/DEPLOYMENT.md#verification-record).

**Farmer Savings** and **Operator Economics** are integrated in the existing app. The redesigned forms use seven farmer inputs / six operator inputs, prominent live estimates and expandable advanced assumptions; [UX research and before/after screenshots](docs/CALCULATOR_UX_RESEARCH.md). They calculate proposed treatment economics, show negative outcomes and sensitivity, accept saved GIS candidate area or manual coverage, and export assumptions/results. The supplied 320-acre / 20%-coverage example gives **$11,200 conventional vs $7,040 targeted = $4,160 estimated savings (37.14%)**. All prices are illustrative; this is not realized savings, a product/rate recommendation or verified label compliance.

The calculators use the same public Render application and URL; the deployment procedure and verified live revision are recorded in [DEPLOYMENT.md](docs/DEPLOYMENT.md). The confidential business simulator is a **separate, opt-in local app**, never a public navigation page:

```bash
PESTPREDICT_INTERNAL_FINANCE=1 python -m streamlit run app/internal_finance.py \
  --server.address 127.0.0.1 --server.port 8503 --server.headless true \
  --browser.gatherUsageStats false
```

It supports editable JSON configurations for proposed plans, active-month billing, overages, inference/support/overhead costs, data collection versus licensing and cash reserves. Public hosted mode always disables it. Keep actual private assumptions/measurements in `.private/`; the checked-in seed is illustrative. Remote access requires separate authentication.

| Documentation | Contents |
|---|---|
| [Farmer savings](docs/FARMER_SAVINGS_CALCULATOR.md) | Exact formulas, treatment area, units, risk, complete example |
| [Operator economics](docs/OPERATOR_ECONOMICS.md) | Billing methods, contribution and break-even jobs |
| [SaaS pricing](docs/SAAS_PRICING_MODEL.md) | Proposed plans, seasonal billing and configuration |
| [Inference costs](docs/INFERENCE_COST_MODEL.md) | Margins, local opt-in measurements and calibration |
| [Data acquisition](docs/DATA_ACQUISITION_BUDGET.md) | Collection/licensing, rights prerequisites, reserves and funding |
| [Assumptions and sources](docs/FINANCIAL_ASSUMPTIONS.md) | Dated primary sources, illustrative inputs and missing validation |
| [Financial validation](docs/FINANCIAL_VALIDATION.md) | Automated and browser verification results |

Pure calculation logic lives in `src/pestpredict/finance/`. Run `python -m pytest -q` for financial, UI and existing ML/GIS tests. The calculator UX redesign is developed on `feature/calculator-ux` and merged through a reviewed PR into Render’s existing `feature/competition-ready-mvp` branch. Auto-deploy is off: a GitHub push is not a deployment. See [deployment and live checks](docs/DEPLOYMENT.md).

## Measured results, qualified

| Weed metric | Original baseline result |
|---|---:|
| Precision | **76.33%** |
| Recall | **87.58%** |
| F1 | **81.57%** |
| IoU | **68.87%** |

These unchanged results cover **all 26 held-out scenes / 9,360,000 valid pixels** from **ONE German maize field** in WeedsGalore. The 104/26/26 train/validation/test spatial partitions keep repeat locations together, but share acquisition dates and field conditions. They are not independent flight/field generalization evidence. Threshold 0.5; checkpoint epoch 19 selected by validation loss.

[Numerical evidence](results/test/metrics.json) · [Evaluation report](docs/EVALUATION.md) · [Model card](docs/MODEL_CARD.md). No superiority over PIX4Dfields, Indiana accuracy, confirmed infestation, chemical reduction or customer savings is established.

## Demonstrate honestly

1. Open a real public WeedsGalore scene and run **automatic analysis**.
2. Inspect probabilities and model-positive pixels; review ground truth/error cases under Model Evaluation.
3. Open **Synthetic GIS sandbox** for geographic mechanics. Its arbitrary coordinates are not attached to a real field. The actual model produces an empty positive mask at 0.5; that result is retained.
4. In Treatment Zones, choose **Synthetic reference mask (GIS test only)** to exercise four nonempty geographic regions, refinement and export. These reference polygons are explicitly tagged and are **not model detections or agricultural validation**.

[3–5 minute script](docs/DEMO_SCRIPT.md) · [Judge Q&A](docs/JUDGE_QA.md) · [Demo guide](docs/DEMO_GUIDE.md) · [Executed QA report](docs/QA_REPORT.md) · [Real browser QA](docs/BROWSER_QA.json).

## Data, inputs and outputs

Three small real 600×600 UAV test scenes and legitimate class masks are redistributed under **CC BY 4.0** with attribution and an included license. They remain pixel-space imagery; no GPS is invented. Original synthetic fixtures exercise GIS without exposing farm coordinates. The approximately 1.9 MB checkpoint is the original project-trained RGB model, not an external pretrained download. [Sample data and modifications](samples/README.md) · [Third-party notices](THIRD_PARTY_NOTICES.md).

Supported: RGB PNG/JPEG, uint8/uint16 GeoTIFF and explicitly scaled float rasters with verified bands; authentic embedded CRS/affine enables geographic output. The shipped checkpoint is RGB. Multispectral architecture/preparation support requires a separately trained compatible model and verified alignment/calibration.

Outputs: weed softmax raster, binary mask, overlay, candidate polygons and provenance. Nongeoreferenced inputs get only pixel-space outputs. Interactive uploads are capped at 200 MiB / 50 million pixels with disk preflight. Large local orthomosaics use the windowed CLI; GIS polygonization still reads a full one-band mask and is not an out-of-core vectorizer.

Private collaborator data, derived images, coordinates, raw data, uploads, general run outputs and large weights are ignored. Private review requires `PESTPREDICT_PRIVATE_REVIEW=1` in a local session; **do not enable it on a public host**. Permission for external display/redistribution is pending.

**Dhyan integration:** DJI M3M imagery was processed locally as **25 prediction-independently sampled 512×512 RGB regions**, using the original frozen model and threshold 0.5. Exact crop transforms, probability/mask rasters and geographic candidate treatment zones were saved and verified. A separate blinded annotation kit contains originals and blank masks. No verified weed ground truth or measured Indiana accuracy exists; public-sharing and competition-display permissions remain unconfirmed. These private artifacts are absent from a clone. [Dataset/access guide](docs/DATASETS.md) · [Private-demo policy](docs/DHYAN_DEMO.md).

The provider has since identified the crop as **corn/maize**, as relayed by the project owner. Row pattern is an annotation cue, not a substitute for reviewed pixel labels. This clarification establishes neither accuracy nor permission to publish the private imagery.

## Architecture

```mermaid
flowchart LR
  A[Local imagery] --> B[Validity / bands / normalization]
  B --> C[U-Net on MPS or CPU]
  C --> D[Overlap-blended probability and mask]
  D --> E[Operator review]
  E --> F[Metric GIS refinement]
  F --> G[Candidate WGS84 GeoJSON]
```

Core logic is callable independently of Streamlit. The map uses no external basemap/CDN. [Architecture](docs/ARCHITECTURE.md) · [Requirements](docs/PRODUCT_REQUIREMENTS.md).

### Model and learning pipeline

The baseline is a **488,739-parameter RGB U-Net trained from scratch**: three encoder levels (16/32/64 channels), bridge 128, GroupNorm and bilinear decoding with skip connections. It learns background, maize and merged weed classes. The app exports the weed softmax channel and a binary threshold mask; it does not identify weed species or choose herbicide rates.

Preparation preserves official scene splits before making padded 256×256 patches (936/234/234). Original species labels 2–5 merge into weed=2; ignore=255 excludes padding/nodata. uint16/65,535 and uint8/255 scaling enter ML; percentile display stretches do not. Paired rotations/flips and input intensity gain augment training. AdamW optimizes weighted cross entropy plus 0.5×weed Dice, seed 42, batch 4, up to 20 epochs; validation loss selected epoch 19. Test evaluation reconstructs every original held-out scene with 64-pixel overlapping tiles and counts each valid source pixel once. A new training run may vary across devices/library versions. [Model card](docs/MODEL_CARD.md).

### Candidate prescription-map generation

The current implementation generates **candidate treatment maps** for review. It traces connected flagged pixels using the source affine, projects them into a local equal-area CRS for metre-based area/distance operations, filters small components, optionally buffers/merges them, and clips to valid coverage, a supplied field boundary and no-treatment exclusions. It exports WGS84 longitude/latitude GeoJSON with model/threshold provenance and `operator_approved=false`. Filtering occurs before clipping, so smaller final fragments may remain.

This preserves raster coordinates but does not establish surveyed positioning, agronomic approval or machinery compatibility. A generic polygon export is not an executable prescription; machine swath, dose, drift, aircraft control and approved application plans remain unfinished. [Implementation and limits](docs/ARCHITECTURE.md).

## CLI, training and evaluation

```bash
python scripts/predict.py --input samples/weedsgalore/2023-06-06_0736/rgb.tif \
  --checkpoint samples/model/unet_rgb.pt --output results/demo/my_run \
  --bands 1 2 3 --band-names R G B --device auto
```

Optional reproduction using the public labeled archive, about 321 MiB:

```bash
python scripts/download_data.py
python scripts/prepare_dataset.py --input data/raw/weedsgalore-dataset \
  --output data/processed/rgb256 --patch-size 256 --bands R G B
python scripts/evaluate.py --data data/processed/rgb256 \
  --checkpoint samples/model/unet_rgb.pt --output results/a_baseline_check \
  --split test --threshold 0.5 --device cpu
```

This reevaluates the bundled original checkpoint without training. To reproduce the training procedure in a new run, using the prepared dataset above:

```bash
python scripts/train.py --data data/processed/rgb256 --config configs/baseline.yaml \
  --output results/a_new_run --device auto
python scripts/evaluate.py --data data/processed/rgb256 \
  --checkpoint results/a_new_run/best.pt --output results/a_new_test --split test
```

Always use new run directories. Never tune on the held-out test or fine-tune on predicted private masks. [Dataset audit](docs/DATASET_AUDIT.md) · [Data card](docs/DATA_CARD.md) · [Model research](docs/MODEL_RESEARCH.md).

## Tests and CI

```bash
ruff check src scripts app tests
ruff format --check src scripts app tests
python -m pytest -q
python scripts/smoke_test.py
python scripts/check_public_assets.py
```

GitHub Actions installs CPU PyTorch, lints/formats, runs unit/UI tests, executes a real public-only inference/GIS smoke and scans tracked files. Local real-Chrome QA additionally exercises live inference, map controls, synthetic-reference export and responsive layout. Optional: install `'.[qa]'`, run the app on port 8502, then `python scripts/browser_smoke.py`.

## Research, limitations and roadmap

Current priorities: permission and expert labels; multiple independently held-out Indiana fields; radiometric/GSD adaptation and surveyed alignment; operator usability/economic validation; then verified equipment integration. One future challenger is shortlisted, not trained. [Competitive research](docs/COMPETITIVE_RESEARCH.md) · [Source ledger](docs/RESEARCH_SOURCES.md) · [Dataset decisions](docs/DATASET_DECISIONS.md) · [Limitations](docs/LIMITATIONS.md) · [Roadmap](docs/ROADMAP.md).

Original code/model licensing is **undecided**, by owner decision; no open-source license is implied. Third-party data retain their explicit rights. [Licensing status](LICENSE_STATUS.md) · [Contributing](CONTRIBUTING.md). Contributor names/roles are not inferred; commit history records actual authorship.

**Research citation:** Celikkan et al., *WeedsGalore: A Multispectral and Multitemporal UAV-Based Dataset for Crop and Weed Segmentation in Agricultural Maize Fields*, WACV 2025. [Paper](https://arxiv.org/abs/2502.13103) · [Official data/code](https://github.com/GFZ/weedsgalore).
