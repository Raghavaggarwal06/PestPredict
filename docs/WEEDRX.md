# WeedRx SegFormer models in PestPredict

Branch `feature/weedrx-segformer`, based on `feature/competition-ready-mvp`.
The app, CLI, evaluation and Dhyan demo now run WeedRx SegFormer models when they are installed.
The frozen U-Net stays available as the baseline and is used automatically when WeedRx weights are absent.

## What changed

| File | Change |
|---|---|
| `src/pestpredict/weedrx.py` | New. SegFormer model, calibration wrapper, manifest loader |
| `src/pestpredict/models.py` | `load_checkpoint()` also opens a WeedRx `.json` manifest; `select_device()` adds `cuda` |
| `src/pestpredict/ui.py` | "Trained model" dropdown: WeedRx Safe / Recall / Accurate, then U-Net baseline |
| `scripts/import_weedrx.py` | New. Installs Kaggle-trained weights into `models/weedrx/` |
| `scripts/predict.py`, `evaluate.py`, `prepare_dhyan_demo.py` | `--device cuda` allowed |
| `tests/test_weedrx.py` | New. Calibration, safe mode, U-Net still loads, import + inference round trip |
| `pyproject.toml` | Optional extra `weedrx` = `segmentation-models-pytorch` |
| `.gitignore` | `models/weedrx/` (weights exceed the repo's 5 MiB asset budget) |

Nothing else in the pipeline changed: same 256 px tiles, 64 px overlap, input scaling (uint8/255,
uint16/65535), validity masks, geospatial zones and exports.

### Threshold 0.5 still means "the validated threshold"

PestPredict thresholds weed probability at 0.5 (and the Dhyan demo freezes 0.5). WeedRx models were
calibrated on WeedsGalore validation data to their own thresholds (e.g. 0.72). The wrapper rescales each
model's probability so its calibrated threshold maps to exactly 0.5. In **Safe** mode the higher of the two
rescaled scores is used, so a pixel is flagged when **either** model flags it (fewest missed weeds).

## Installation

```bash
git clone -b feature/weedrx-segformer https://github.com/Raghavaggarwal06/PestPredict.git
cd PestPredict
python -m venv .venv
# macOS/Linux: source .venv/bin/activate      Windows: .venv\Scripts\activate
pip install -e ".[demo,test,weedrx]"
```
CPU-only PyTorch is enough to run the app. Windows/Linux without an NVIDIA GPU can install the smaller CPU
build first: `pip install torch --index-url https://download.pytorch.org/whl/cpu`.

## Where the weights go

Weights are **not** in git (recall ≈ 50 MB, accurate ≈ 125 MB after float16 conversion; the repo limit is 5 MiB).

1. Download from the Kaggle notebook's **Output** tab: `models/model_recall_rgb.pt` and `models/model_accurate_rgb.pt`
   (optionally `runs/recall_rgb/report.json` and `runs/accurate_rgb/report.json`).
2. Install them:
   ```bash
   python scripts/import_weedrx.py --recall path/to/model_recall_rgb.pt --accurate path/to/model_accurate_rgb.pt \
       --recall-report path/to/recall_rgb/report.json --accurate-report path/to/accurate_rgb/report.json
   ```
   This writes `models/weedrx/recall.pt`, `accurate.pt` (float16) and `safe.json`, `recall.json`, `accurate.json`.
3. Share them with the team **outside the repo**: a GitHub Release on this repository (assets up to 2 GB, not
   part of git history) or a shared drive. Each teammate downloads the two `model_*.pt` files and runs step 2.

`--trained-on weedsgalore-official` (default) records that training used the official WeedsGalore split
files, so `scripts/evaluate.py` accepts the model on the same 26 test scenes as the U-Net. If a model was
trained with extra datasets, pass `--trained-on other`; evaluation will then refuse the baseline test.

## Run

```bash
streamlit run app/streamlit_app.py                     # pick "WeedRx SegFormer · Safe" in Field analysis
python scripts/predict.py --checkpoint models/weedrx/safe.json --input field.tif --output results/run1
pytest tests/test_weedrx.py                            # full round trip needs segmentation-models-pytorch
```
The hosted Render demo (free plan, 512 MB RAM, no weights in git) keeps using the U-Net baseline.
Running two SegFormer models there would need the weights downloaded at build time and more memory.

## Training summary

| | Recall model | Accurate model |
|---|---|---|
| Architecture | SegFormer MiT-B2 (≈25 M params) | SegFormer MiT-B4 (≈62 M params) |
| Init | ImageNet-pretrained | ImageNet-pretrained |
| Loss | focal Tversky (α 0.3, β 0.7) + 0.5 × class-weighted CE | class-weighted CE + 0.5 × weed Dice |
| Best epoch / threshold chosen by | precision at 95 % validation pixel recall | validation pixel F1 |
| Data | WeedsGalore RGB, official 104/26/26 scene split, 256 px tiles at 2.5 mm (849 / 234 / 234 tiles) | same |
| Hardware | Kaggle Tesla T4, mixed precision | same |
| Baseline for comparison | U-Net, 0.49 M params, from scratch, threshold 0.5 | |

Augmentation: rotations, flips, brightness/offset/gamma jitter; weedy tiles sampled 1.5 to 2× as often.

## Results and error analysis

**Status:** the numbers below are **validation** results (26 held-out scenes, all 9,360,000 labelled pixels)
read from the training log of the accurate model at epoch 19. The test-set numbers come from
`runs/<run>/report.json` ("test: weedsgalore only") and from `scripts/evaluate.py`; add them here once
training finishes. Validation and test scenes are different, so do not treat the comparison below as final.

### Pixel level (weed vs not weed)

| | U-Net baseline (test) | WeedRx accurate (validation, ep. 19) |
|---|---|---|
| Precision | 0.763 | **0.820** |
| Recall | 0.876 | 0.874 |
| F1 | 0.816 | **0.846** |
| IoU | 0.689 | **0.734** |
| True positives | 435,473 | 385,057 |
| False positives | 135,061 | **84,330** |
| False negatives | 61,763 | 55,538 |
| Weed share of pixels | 5.3 % | 4.7 % |

Same recall, about 29 % fewer false-alarm pixels per detected weed pixel (0.22 vs 0.31). The model marks 5.0 % of pixels as
weed against 4.7 % truly weed, so it is not over-painting.

**What the false negatives are.** 55,538 missed pixels ≈ 0.35 m² of weed at 2.5 mm/px, over ≈ 96 m² of
validation ground. Almost all lie at leaf edges or thin leaves of weeds whose main body was detected:
measured on spray cells (next table) the weed area left unsprayed is roughly 70 to 1,000 times smaller.

### Spray-cell level (a cell is sprayed if any pixel passes the threshold)

| | 0.32 m cells | 0.64 m cells |
|---|---|---|
| Cells (weedy) | 650 (520, 80 %) | 234 (214, 91 %) |
| Weedy cells sprayed / missed | 486 / **34** | 210 / **4** |
| Clean cells sprayed / skipped | 49 / 81 | 14 / 6 |
| Recall / precision | 0.935 / 0.908 | 0.981 / 0.938 |
| IoU | **0.854** | 0.92 |
| IoU of "spray every cell" | 0.80 | 0.915 |
| Cells skipped (cut out) | 17.7 % (perfect: 20 %) | 4.3 % (perfect: 8.5 %) |
| Weed area left unsprayed | 0.19 % ≈ 52 cm² | 0.01 % ≈ 3 cm² |

**Reading this honestly.** WeedsGalore is a weedy field: weeds cover only 4.7 % of the ground but appear in
91 % of 64 cm cells. At 0.64 m the model barely beats spraying everything (IoU 0.92 vs 0.915) because
almost nothing can be skipped. At 0.32 m it clearly beats it (0.854 vs 0.80) while missing 0.19 % of weed
area. Real savings can only be measured on fields with patchy weeds.

**Persistent misses.** The same 4 weedy 0.64 m cells were missed in every epoch by both models. Likely tiny
seedlings, weeds cut by a tile edge, or label noise; they should be inspected visually before claiming
better than ~98 % cell recall.

### Recall model and Safe mode

Early validation (epoch 1): pixel recall 0.95 (fixed by design) at precision 0.684; 0.64 m cell recall 0.981,
weed area left unsprayed 0.06 %. Final numbers: `runs/recall_rgb/report.md`. Thresholds can be tightened
afterwards without retraining, e.g. 100 % validation cell recall:
`python -m weedrx.train --config configs/recall.yaml --eval-only --set select.target_pixel_recall=0.99 select.target_cell_recall=1.0`
(in the WeedRx training code), then re-run `scripts/import_weedrx.py`.

## Limitations (in addition to docs/LIMITATIONS.md)

- One field (Potsdam, Germany), one camera, four dates. No Indiana data; transfer to Indiana corn is unmeasured.
- Validation scenes chose the best epoch and the thresholds; only the test scenes are an unbiased estimate.
- Inputs must match the training scale (≈2.5 mm/px RGB). A 5 mm DJI Terra map is twice as coarse; tiny weeds may
  disappear. Resample to 2.5 mm or retrain at the map's resolution.
- Safe mode runs two SegFormers (~87 M parameters vs the U-Net's 0.49 M): much slower on CPU. Not yet timed;
  measure on your laptop before large orthomosaics, or use a GPU (`--device cuda`).
- Float16 weight storage changes probabilities by under ~0.005; borderline pixels can flip.
