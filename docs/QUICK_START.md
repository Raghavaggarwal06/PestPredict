# Quick start

Use native arm64 Python 3.13 on an Apple Silicon Mac; Python 3.12 CPU CI is also configured. From a clean checkout:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[demo,test]'
python scripts/smoke_test.py
python -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 \
  --server.port 8501 --server.headless true --browser.gatherUsageStats false
```

Open `http://127.0.0.1:8501`. No dataset download, API credential or training run is needed for the bundled public demo. Use an available port if 8501 is already occupied. The app automatically chooses MPS when accessible and CPU otherwise. Sandboxed tool sessions may hide MPS; a normal terminal can use it. The public default never enables private review.

## Public demo

Dashboard → real scene → **Open analysis** → **Run automatic analysis**. Inspect overlay and probability; adjust the review threshold if needed. Model Evaluation displays the immutable full-test metrics and per-scene failure cases. Real scene samples have no geographic reference: geographic export is correctly unavailable.

Dashboard → **Open synthetic field** → Treatment Zones → **Synthetic reference mask (GIS test only)** → Generate. Inspect four synthetic regions and download WGS84 GeoJSON. Model prediction on this geometric image is honestly empty at 0.5; the reference-mask option is clearly separate, not a hidden substitute for model output.

## CLI inference and GIS

```bash
python scripts/predict.py --input samples/weedsgalore/2023-06-06_0736/rgb.tif \
  --checkpoint samples/model/unet_rgb.pt --output results/demo/my_scene \
  --bands 1 2 3 --band-names R G B --device auto
python scripts/export_zones.py --mask samples/synthetic/reference_mask.tif \
  --output results/demo/reference_zones.geojson --min-area-m2 0 --buffer-m 0
```

Use a fresh output directory for each inference run. The second command exercises synthetic geometry, not model detections. No executable prescription or dose is produced.

RGB PNG/JPEG and 8-/16-bit GeoTIFFs are supported. Embedded CRS/affine are required for real geographic output. Float imagery needs a verified `--scale`; per-band values are supported by CLI. The shipped model is RGB; optional five-band architecture support requires a separately trained compatible checkpoint. Never substitute colorized NDVI or arbitrary NIR values for RGB.

## Training and evaluation, optional

```bash
python scripts/download_data.py
python scripts/prepare_dataset.py --input data/raw/weedsgalore-dataset \
  --output data/processed/rgb256 --patch-size 256 --bands R G B
python scripts/train.py --data data/processed/rgb256 --config configs/baseline.yaml \
  --output results/a_new_training_run --device auto
python scripts/evaluate.py --data data/processed/rgb256 \
  --checkpoint results/a_new_training_run/best.pt --output results/a_new_test \
  --split test --device auto
```

The labeled download is about 321 MiB; the much larger orthomosaic archive is never automatically fetched. Original benchmark files/checkpoint are not overwritten. Split source scenes/spatial groups before patches, and use validation only for model/threshold selection. A new run is not promised to reproduce floating-point results bitwise.

## Limits and common errors

Interactive upload: 200 MiB; interactive processing: 50 million pixels, with disk preflight. Larger local fields should use the windowed CLI and adequate disk. GIS reads the full one-band mask and can be expensive. Missing checkpoint: restore the curated sample weight or train locally. Bad bands/float scaling: verify actual sensor metadata. Missing CRS: retain pixel-space output; never invent GPS. Invalid boundary: provide WGS84 Polygon/MultiPolygon GeoJSON without a legacy `crs` member.

For authorized **private local review only**, set `PESTPREDICT_PRIVATE_REVIEW=1` when starting the app. This does not establish public-display permission. Do not set it on a public host. Private sample preparation and annotation details remain in the local ignored audit archive; only saved windows are loaded by the view.
