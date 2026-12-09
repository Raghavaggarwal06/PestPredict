# Executed evaluation — December 1, 2026

## Dataset and separation

**WeedsGalore** was actually downloaded and used. Original scene crops: 156, each 600×600, with aligned uint16 channels. RGB `[R,G,B]` divided by 65,535 enters the model. Dense semantic values map to background=0, maize=1, weed=2 (original species values 2–5 merged), ignore=255. [Dataset provenance and primary sources](DATASET_AUDIT.md), [download attribution](../data/README.md).

The **authors' spatial** train/validation/test split was preserved before patch generation: 104/26/26 scenes, yielding 936/234/234 padded 256×256 training/validation/test patches. Per the authors' split protocol, observations of the same ground locations across dates stay together. The exact scene IDs and SHA256 hashes of the three source split files are in the prepared manifest and checkpoint provenance. This is a **single-field spatial holdout**, not an independent-field benchmark. No overlapping tiles from one scene were randomly divided between subsets.

Training used only train scenes; validation loss selected the checkpoint. Test scenes were evaluated after training was complete. No threshold/model changes were made using the test result. The test evaluator loaded every held-out original scene, reconstructed probabilities with the same overlap-blending logic used for inference, and counted **each valid source pixel exactly once**. Ignore/padding/nodata never enter the metric counts. The test contains 26×600×600 = **9,360,000 valid pixels**.

## Actual model and run

- Conventional three-level U-Net, from scratch: widths 16/32/64, bridge 128, bilinear decoder with skip connections, GroupNorm, three logits, **488,739 parameters**.
- Weighted cross entropy using inverse square-root class frequencies measured on training data, plus 0.5×weed Dice loss. AdamW, learning rate 0.001, weight decay 0.0001, batch 4.
- Shared 90° rotations and flips preserve image/mask alignment; image intensity gain 0.9–1.1. No manual per-field positive/negative input clicks.
- Seed 42 for Python, NumPy, PyTorch and DataLoader generator. MPS floating-point runs may not be bitwise identical across library/hardware versions.
- Maximum 20 epochs, early-stop patience 5; completed 20. **Epoch 19** had the lowest validation loss, **0.371428843237396**, and was used for all reported results.
- Fixed weed softmax threshold **0.5**; inference patches 256×256, overlap 64, tapered positive weights. Crop-versus-background accuracy is not the principal claim; the scored detection is weed versus all non-weed.
- Actual runtime: MPS on this Apple Silicon Mac; Python 3.13.2, PyTorch 2.15.0, macOS 15.7.4 arm64. Sum of measured epoch processing times: **269.32 seconds**; excludes preparation/install/evaluation and is not a guaranteed runtime. CPU inference was also run on a real scene.

Saved evidence: [configuration](../configs/baseline.yaml), [exact dependencies](../requirements-lock.txt), [run provenance](../results/unet_rgb/run.json), [epoch history](../results/unet_rgb/history.json), [training curve](../results/unet_rgb/training_curve.png). Local trained weights: `results/unet_rgb/best.pt` (ignored by Git).

Checkpoint SHA256:

```text
98a30904d5ce0a00cb0acfec768616707ed200604d758c440c2de63301de88cd
```

## Held-out test results

Metrics aggregate the confusion counts over the entire set, rather than averaging attractive tiles.

| Metric | U-Net RGB | Excess-green vegetation baseline |
|---|---:|---:|
| Weed precision | 76.3273% | 32.1290% |
| Weed recall | 87.5787% | 79.4669% |
| Weed F1 | 81.5668% | 45.7578% |
| Weed IoU | 68.8716% | 29.6662% |
| Ground-truth weed prevalence | 5.3124% | 5.3124% |
| Predicted positive coverage | 6.0954% | 13.1394% |

Baseline: fixed `(2G-R-B)/(R+G+B)>0.1` using the same RGB inputs and same valid pixels. This flags **vegetation**, including maize, and therefore is not a trained crop-versus-weed classifier. It is not PIX4Dfields or a proxy measurement of PIX4D performance.

Confusion matrix (rows = truth; columns = prediction):

| | Predicted non-weed | Predicted weed |
|---|---:|---:|
| Actual non-weed | 8,727,703 | 135,061 |
| Actual weed | 61,763 | 435,473 |

Precision=TP/(TP+FP), recall=TP/(TP+FN), F1=2TP/(2TP+FP+FN), IoU=TP/(TP+FP+FN). Undefined denominators are recorded as null, never silently perfect scores. Overall pixel accuracy is deliberately omitted.

[Full numerical results and per-scene metrics](../results/test/metrics.json), [confusion plot](../results/test/confusion_matrix.png). The original dataset authors' published model scores are **not** our scores and are not copied into this report.

## Qualitative evidence and failure cases

Every test scene has an original/ground-truth/prediction/error panel under `results/test/examples/`. Error colors: true positives green, false positives orange, false negatives blue. Selection of the examples below follows a documented count rule; none of the metric totals depend on which examples are displayed.

- [2023-06-15_0735](../samples/predictions/2023-06-15_0735/overlay.png): largest true-positive count, **160,389 pixels**; also largest false-positive count, **33,329 pixels**. This shows successful weed coverage alongside maize/edge confusions.
- `2023-06-15_0169` (full local evaluation artifact): largest missed-weed count, **12,156 pixels**.
- [2023-05-25_0170](../samples/predictions/2023-05-25_0170/overlay.png): difficult early-season scene, IoU **0.0832**, demonstrating that the pooled score hides considerable scene variation.

The per-scene table includes many weak early-season cases; this prototype is not uniformly reliable. No field-level confidence interval is provided: there is only one field and one seeded training run.

## Complete field and GIS demonstration

Input: actual GFZ `2023-06-06_om.tif`, 21,912×23,757 pixels, RGB uint8, embedded EPSG:4326 and affine. A bounded download verified the ZIP member CRC and size. The model processed **all 14,136 windows at native resolution**; no field was fabricated from training tiles. Nodata/black and inspected all-white fill were excluded. Valid footprint: **314,076,311 pixels**; raw predicted weed: **29,133,157 pixels**, or **9.2758%** of valid imagery. Local artifacts: `results/field/prediction.json`, `overlay.png`, and `original_preview.png` (not distributed).

This image is **unlabeled**, comes from the same field as the training scenes, and is an 8-bit RGB orthomosaic rather than the training sensor's 16-bit channels. No orthomosaic accuracy score, independent-field result, confirmed infestation area, or herbicide saving is established. Visualization stretches are display-only; they do not enter model inference.

Geographic export polygonizes model predictions at their original affine positions, computes metric areas in a local equal-area projection, defaults to zero treatment buffer, and writes WGS84 longitude/latitude GeoJSON. The executed demonstration's minimum connected area is **0.01 m²**, buffer **0 m**. It produced **1,929 zones**, totaling **43.4503 m²**, or **2.2346%** of the **1,944.4097 m²** valid imagery footprint. This filter discards many small model-positive regions; the filtered zone share is substantially smaller than the raw 9.2758% pixel share. The filter is an illustrative review setting, not an agronomically validated minimum weed size.

See the local export summary (`results/field/candidate_zones.summary.json`, not distributed) and local `results/field/candidate_zones.geojson` (about 47 MB; native polygon boundaries retained). No authoritative crop boundary or no-treatment zones were supplied; eligible area is valid imagery, including headlands. These files are **operator-reviewable candidates**, not an executable spraying mission. A complete raster verification checked every source/output pixel for nodata and threshold agreement and confirmed CRS/affine preservation: local verification result (`results/field/verification.json`, not distributed).

## Appropriate presentation claims

“We implemented and ran automatic weed segmentation without per-field positive/negative clicks. On 26 spatially held-out scenes from one public German maize dataset, our small RGB U-Net achieved 81.57% weed F1 and 68.87% weed IoU. We also processed a complete real georeferenced field and exported candidate treatment zones for review. Indiana field performance and orthomosaic accuracy remain unvalidated.”

Do not claim better accuracy than PIX4Dfields, herbicide reduction, readiness for autonomous spraying, or generalization to all Indiana farms. [Validation priorities and remaining limitations](LIMITATIONS.md).

## Verification executed

- `python -m pytest -q`: **18 passed**, including three/five-band model shapes and checkpoint round trips, ignore-aware loss/metrics, 8/16-bit and floating-point input, alpha/nodata, tile coverage, probability blending, real affine/polygon areas, geographic CRS and feet conversion, buffers/boundaries/exclusions, threshold adjustment and export provenance. Synthetic arrays are used only as unit fixtures, not as training or accuracy data.
- `python scripts/verify_artifacts.py --prediction results/field`: checked all source/output pixels, preserving CRS/affine, valid-region agreement, finite probabilities and exact threshold/mask agreement.
- Actual exported GeoJSON: 1,929 valid geometries, longitude/latitude bounds checked; sum of WGS84 geometries reprojected into the area CRS was 43.45029383308298 m², matching the recorded 43.45029383328316 m² within numerical tolerance.
- Streamlit AppTest: actual saved field loads without exceptions, displays 43.45 m² candidate area, offers mask and GeoJSON downloads, and displays the required research warning. Real scene threshold adjustment updates all-mask coverage without model retraining. local app smoke result (`results/app_smoke.json`, not distributed).
- Local server health endpoint returned `ok` on `127.0.0.1:8501`; dependency check reported no broken requirements.

Public release note: the original full-set numerical evidence is unchanged. Only three attributed real scenes and their derived outputs are curated for redistribution; other historical run artifacts stay local. See the new [public demo guide](DEMO_GUIDE.md).

## Subsequent multi-dataset study — December 9, 2026

The record above remains the historical original-model evaluation. The new [model comparison](MODEL_COMPARISON.md) reexecutes that exact 26-scene operating-point protocol and adds a separate CoFly external-field binary test for the original and new checkpoints. [Dataset integration](DATASET_INTEGRATION.md) explains why overlapping WeedMap maps are all training data and why CoFly cannot provide crop IoU. Complete numerical evidence, source-specific and pixel-pooled metrics, three-class confusion matrices, deltas and timing are separate from the preserved original `results/test/metrics.json`. No Indiana accuracy or live-default change is implied.
