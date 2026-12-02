# PestPredict.AI

**Automatic UAV weed segmentation. Geographic candidates. Human review.**

A Purdue-affiliated student startup research project exploring local precision-agriculture workflows. Purdue affiliation does not imply formal institutional endorsement. **Research prototype — not validated for autonomous spraying.**

![Actual working public-safe dashboard](docs/images/dashboard.png)

*Real screenshot from the running application. Imagery: WeedsGalore / Celikkan et al., CC BY 4.0. No private collaborator imagery is shown.*

## Run the public demo

Native Python 3.13 on Apple Silicon is the recommended local environment; CPU tests also run in CI. The bundled small model and attributed scenes let you demonstrate inference without a dataset download, cloud service or new training run.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[demo,test]'
python scripts/smoke_test.py
python -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 \
  --server.port 8501 --server.headless true --browser.gatherUsageStats false
```

Open **http://127.0.0.1:8501**. If that port is already occupied, use an available port. PyTorch selects MPS when accessible, with CPU fallback. No CUDA setup is required. [Quick start and troubleshooting](docs/QUICK_START.md).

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
