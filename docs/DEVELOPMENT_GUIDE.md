# Development and reproduction guide

Read [TEAM_HANDOFF.md](TEAM_HANDOFF.md) for agricultural interpretation and [ARCHITECTURE.md](ARCHITECTURE.md) for implementation boundaries. Run commands from the repository root. Training/download sections are optional, not prerequisites for the sample demo.

## Clone the correct branch

```bash
git clone --branch feature/competition-ready-mvp --single-branch https://github.com/Raghavaggarwal06/PestPredict.git
cd PestPredict
git status
```

The product and handoff are on this branch in [PR #1](https://github.com/Raghavaggarwal06/PestPredict/pull/1). Until merged, default `main` contains only initial policy files. A default-branch clone can be used after the team merges the PR. Do not replace an existing checkout or reset/force-push to match this guide.

## Python environment

Mac Apple Silicon Python 3.13 and Linux Python 3.12 CPU are tested paths. Package metadata requires Python >=3.11; prefer tested versions for onboarding. Install Git and a native supported Python interpreter first.

macOS/Linux shell:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[demo,test]'
python -m pip check
```

Use `python3.12` instead of `python3.13` on Linux with Python 3.12. Do not copy another computer's virtual environment. `pyproject.toml` is the portable dependency declaration. `requirements-lock.txt` records the original development environment, not a cross-platform hardware/runtime guarantee.

Windows PowerShell equivalent (documented, not locally tested):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[demo,test]'
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts/smoke_test.py
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --browser.gatherUsageStats false
```

This uses the environment's Python directly, so PowerShell activation-policy changes are unnecessary. Substitute that interpreter for `python` in subsequent examples. If a compiled GIS/PyTorch wheel is unavailable, use a supported tested interpreter rather than an arbitrary source-build workaround.

The device selector supports `auto`, `cpu` and `mps`, not CUDA. `auto` chooses MPS when available in the process, otherwise CPU. Explicit unavailable MPS is rejected. For a device failure, retry the CLI with `--device cpu`; automatic recovery after an MPS execution failure is not implemented.

## Public demo and acceptance check

```bash
python scripts/smoke_test.py
python -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 \
  --server.port 8501 --server.headless true --browser.gatherUsageStats false
```

Open `http://127.0.0.1:8501`. If occupied, choose another port. Stop your server with Ctrl+C. No API key, external dataset or private artifacts are needed. The smoke test runs actual CPU inference on a real public scene and validates a four-region synthetic GIS export in a temporary directory.

Acceptance: Dashboard → real scene → Run automatic analysis → probability/overlay → threshold adjustment → Model Evaluation → synthetic GIS sandbox → Treatment Zones → Synthetic reference mask (GIS test only) → Generate → download GeoJSON. Real scene crops have no CRS and cannot export geography. The synthetic model mask is empty at 0.5; its reference-mask route is a separate GIS test, not substituted model output.

## CLI inference and outputs

```bash
python scripts/predict.py --input samples/weedsgalore/2023-06-06_0736/rgb.tif \
  --checkpoint samples/model/unet_rgb.pt --output results/demo/aryan_scene_v1 \
  --bands 1 2 3 --band-names R G B --device auto
```

Use a fresh directory on each run; existing prediction metadata is not overwritten. This produces pixel-space probability `.npy`, binary PNG, preview, overlay and `prediction.json`. Genuine georeferenced TIFFs instead produce probability/mask TIFFs with source CRS/affine. Integer scaling is dtype-based; floats need `--scale`. Band names/order must match the checkpoint; alpha is not an input band. Inspect flags with `python scripts/predict.py --help`.

Geographic export is separate: `python scripts/export_zones.py --help`. Supply a genuinely georeferenced binary mask using `--mask`, a fresh `--output`, and its `prediction.json` using `--prediction-metadata`. Optional `--min-area-m2`, `--buffer-m`, `--merge-distance-m`, `--boundary` and `--exclude` match UI rules. Changing threshold also requires aligned `--probability`. Outputs use WGS84, with metric area/distance calculations. For a runnable nonempty public GIS exercise, use the UI synthetic reference route or smoke test; neither is agricultural validation.

## Reevaluate the existing benchmark without retraining

The checkpoint is already included. All labeled scenes are needed only for the complete 26-scene evaluation. The download is about 321 MiB with at least 2 GB free required; allow additional space for prepared patches and outputs.

```bash
python scripts/download_data.py
python scripts/prepare_dataset.py --input data/raw/weedsgalore-dataset \
  --output data/processed/aryan_rgb256_v1 --patch-size 256 --bands R G B
python scripts/evaluate.py --data data/processed/aryan_rgb256_v1 \
  --checkpoint samples/model/unet_rgb.pt --output results/aryan_baseline_check_v1 \
  --split test --threshold 0.5 --device cpu
```

The downloader verifies the official archive SHA256. Preparation preserves official split lists/hashes and records the local raw root. Evaluation verifies checkpoint/split provenance and train/test separation, reads original scenes and counts valid pixels once. If moving prepared data between computers, use `--raw-root` with the new local raw-data location or prepare afresh; the manifest's old absolute root otherwise remains wrong.

Compare the new report with `results/test/metrics.json`: model identifier, 26 scenes, threshold 0.5, 9,360,000 valid pixels, pooled confusion counts and rounded metrics. Backend differences may cause tiny probability/mask differences; report them rather than editing the original benchmark. Three demo scenes cannot reproduce the full-set aggregate.

Inspect checkpoint identity:

```bash
python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('samples/model/unet_rgb.pt').read_bytes()).hexdigest())"
```

Expected SHA256: `98a30904d5ce0a00cb0acfec768616707ed200604d758c440c2de63301de88cd`, matching the test report's model identifier. No third-party checkpoint download is needed. Original weight licensing remains undecided.

## Reproduce training procedure, optional

Do not retrain for ordinary onboarding. For a deliberate new experiment, use the prepared data and new output directories:

```bash
python scripts/train.py --data data/processed/aryan_rgb256_v1 \
  --config configs/baseline.yaml --output results/aryan_training_v1 --device auto
python scripts/evaluate.py --data data/processed/aryan_rgb256_v1 \
  --checkpoint results/aryan_training_v1/best.pt --output results/aryan_new_test_v1 \
  --split test --threshold 0.5 --device cpu
```

The original run used seed 42, 20 epochs, batch 4, AdamW learning rate 0.001, weighted cross entropy + 0.5 weed Dice and validation-loss checkpoint selection (epoch 19 originally). Training writes `best.pt`, `history.json`, `run.json` and a curve. A new run reproduces the procedure, not guaranteed bitwise weights or identical accuracy. Record settings, input/split hashes, environment, device, seed, runtime and selection rule. Use validation for choices and reserve test for final measurement. Never train on private predicted masks or repeatedly tune on inspected test examples.

Do not overwrite original benchmark files, baseline configuration or curated checkpoint to present a new experiment as the old result. [MODEL_RESEARCH.md](MODEL_RESEARCH.md) contains the untrained future challenger; it is not implemented/trained by this handoff.

## Automated checks and optional browser QA

```bash
ruff check src scripts app tests
ruff format --check src scripts app tests
python -m compileall -q src scripts app
python -m pytest -q
python scripts/smoke_test.py
python scripts/check_public_assets.py
```

The existing suite has 38 tests: bands/scales, alpha/nodata, overlap/borders, threshold reuse, crop transforms, metric area, clipping/exclusions, merging, invalid/oversized uploads, checkpoints, UI routes and private saved-view behavior. Fixtures do not need Dhyan's data. One expected Rasterio warning reports absent georeferencing on an intentionally nongeoreferenced crop. [CI](../.github/workflows/ci.yml) uses Python 3.12 and CPU PyTorch 2.6.0, then lint/format/compile, tests, smoke and publication audit.

Optional real-browser checks require the `qa` extra and local Chrome:

```bash
python -m pip install -e '.[demo,test,qa]'
python -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 \
  --server.port 8502 --server.headless true --browser.gatherUsageStats false
```

In a second terminal with the same environment:

```bash
python scripts/browser_smoke.py --url http://127.0.0.1:8502
```

The script blocks external browser requests, tests live inference/threshold/map/export and writes public-only screenshots plus `docs/BROWSER_QA.json`. Review changed files before committing. Optional Playwright Chromium can be used with `--browser chromium`; browser installation is separate from Python dependencies and unnecessary for unit tests. Keep private review disabled for public browser QA.

## Private data and annotations

Missing `.private/` is normal. GitHub cannot supply Dhyan images, outputs, coordinates or annotation kit. Seek authorized access via provider/project owner; do not upload the data to GitHub, a labeling website or a public demo. [Private-demo policy](DHYAN_DEMO.md) and [dataset guide](DATASETS.md) explain the current integration and rights.

The preparation entry point is `python scripts/prepare_dhyan_demo.py --help`. It requires a verified original RGB orthomosaic for selection, a fresh ignored private directory and a trained RGB checkpoint. Its default checkpoint is local `results/unet_rgb/best.pt`; on a clone, explicitly use `--checkpoint samples/model/unet_rgb.pt` if authorized preparation is needed. Selection/inference can run separately. Do not recreate saved work or load an entire orthomosaic into RAM. The viewer expects `.private/dhyan_demo/`; another preparation directory does not automatically switch it.

For authorized local review with existing artifacts, set `PESTPREDICT_PRIVATE_REVIEW=1` in the Streamlit process. This is neither a display-permission grant nor authentication. Competition/public review stays on public assets unless permission is confirmed. Give an authorized agronomist only the blinded kit, never overlays during labeling. Expert-mask import/evaluation remains future work.

## Contribution and publication

Start a personal branch from the checked-out product branch and inspect `git status` before editing. Prefer reusable package functions to ML/GIS logic duplicated in Streamlit. Document agricultural protocols with evidence; private field notes stay outside Git.

Before committing: inspect `git diff`, stage explicit safe paths, inspect `git diff --cached --stat` and `git diff --cached --check`, run `python scripts/check_public_assets.py`, then manually review staged paths/content. The checker examines tracked/staged files; untracked files are not automatically approved. `.gitignore` excludes private/raw/processed data, environments, secrets, general weights and most results. Public sample exceptions carry rights/fingerprints; never force-add farm data around those rules. Even a public-input run can write personal source paths into its local metadata.

Fetch before pushing and compare your branch with its remote. Commit the final change and actual checks, push a feature branch and open/update a PR. Do not force-push or overwrite teammates. See [CONTRIBUTING.md](../CONTRIBUTING.md). Original licensing stays [undecided](../LICENSE_STATUS.md); retain third-party attribution.
