# Multi-source training — December 13, 2026

This is an executed local research study for AgriGuard, separate from the preserved [December 9 study](MULTI_DATASET_TRAINING.md). Final numerical tables are in [benchmarks](MODEL_BENCHMARKS.md) and [generalization evaluation](GENERALIZATION_EVALUATION.md). Nothing in this workflow deploys a model or transfers private imagery.

## Data and immutable inputs

[Selection and field roles](DATASET_SELECTION_STRATEGY.md), [full audit](WEED_DATASET_MASTER_AUDIT.md), [protocol](../research/expansion/protocol.json), [prepared manifest](../research/expansion/dataset_manifest.json), [payload audit](../research/expansion/payload_audit.json), and [acquisition evidence](../research/expansion/acquisition/).

Training uses 104 WeedsGalore scenes, 557 valid WeedMap RGB tiles, and 300 PhenoBench official training images. The resulting 961 source images produce 7,699 cached 256 px training patches: 936 WG, 1,963 WeedMap, and 4,800 PhenoBench. Independent LCAS validation fields have 20 images each. Carrot-Weed's 39-image collection remains entirely in the fresh ground-level test role. CoFly is a previously inspected aerial diagnostic only.

PhenoBench's entire 7.63 GB archive was checked against the published MD5, then only the 300 selected images and matching masks plus README were extracted. Selection is a stable hash ordering (`42/date/filename`), 100 per date, with no model or weed-density input. All original archives/files are preserved. LCAS archives pass ZIP CRC and recorded SHA256 checks; their SHA256s were measured locally, not falsely described as publisher signatures. The official ImageNet ResNet-18 encoder matches its published filename hash prefix and recorded full SHA256. Raw data/weights remain ignored.

## Label and preprocessing contracts

| Source | Input labels | Project labels |
|---|---|---|
| WeedsGalore | 0 background,1 crop,2–5 weed species | 0,1,2;255 ignore |
| WeedMap | verified color palette; author-confirmed indexed export bug | black0,green1,red2; actual coverage0valid/255invalid |
| PhenoBench | 0 background,1 crop,2 weed,3/4 partial plants | 0,1,2;3/4→255 |
| LCAS full truth | black nonvegetation,red crop,blue weed,dual red/blue | 0,1,2;dual→255; partial masks unused |
| Carrot-Weed | 0 ground,1 weed,2 carrot | 0,2,1 respectively |
| CoFly diagnostic | 0 nonweed,1/2/3 weed species | binary only; no crop or soil IoU |

RGB order is explicit. uint8 uses /255 and uint16 /65535; unknown spectral arrays are refused. Alpha/validity and ignore values keep their existing meanings. No visualization stretch is training calibration. CWFID red/NIR/red is excluded. Additional spectral bands are not fabricated into RGB. Native resolution is retained; GSD differences remain actual domain differences. The optional D transform changes apparent scale as augmentation and is not physical GSD calibration.

All five WeedMap maps stay in one training overlap component. WeedMap and PhenoBench additionally share one conservative Bonn-site group, so unresolved historical plot identity cannot leak across the new field splits. Exact canonical normalized-image hashes and a 63-bit perceptual-hash screen found no cross-split matches. Perceptual hashing cannot prove the absence of arbitrary partial overlap; whole-field grouping is the primary protection. There is no random patch holdout.

## Experiments and matched factors

- **A:** existing improved WG-only base24 U-Net, 1,097,715 parameters. Its original 26-scene CPU test confusion matrix was reproduced exactly. Original base16 and previous combined C2 are separately frozen legacy comparators, not newly trained models.
- **B:** fresh base24 U-Net, all three UAV sources, seed 42, maximum 30 epochs, patience 8, batch 8, 960 samples/epoch, AdamW lr0.001, weight decay0.0001, cosine minimum 0.00001, gradient clip5. Loss is inverse-square-root training class weighted CE +0.5 weed Dice. Each source's class distribution contributes according to its sampling mass.
- **C:** ImageNet ResNet-18 encoder U-Net, 12,472,419 parameters, same data/sampler/loss/budget/validation as B. Encoder lr0.0001, decoder lr0.001. ImageNet mean `[0.485,0.456,0.406]` and std `[0.229,0.224,0.225]` are applied inside the model after dtype scaling. Small mixed-domain batches retain the pretrained encoder BatchNorm running statistics. The encoder is otherwise trainable.
- **D:** one preregistered follow-up if C's independent validation macro weed F1 is below0.6 or crop-to-weed FP exceeds0.05. It restarts from the same ImageNet initialization and adds stronger gamma/channel-gain and apparent-scale augmentation. The decision and validation evidence are recorded. No test result triggers this experiment.
- **E:** separate multispectral experiment deferred: no new verified multi-field spectral split. No false-color RGB or private labels are invented.

Source sampling mass is WG0.5, WeedMap0.25, PhenoBench0.25, with a bounded1.5 positive-patch boost within a source. Standard augmentation uses shared 90-degree rotations/flips, brightness gain0.8–1.2, gamma0.8–1.2, offset±0.025 and channel gain0.9–1.1. D uses gamma0.65–1.5, channel gain0.75–1.25 and isotropic apparent scale0.75–1.5 with matched nearest-neighbor labels/ignore padding. No test-fitted normalization, pseudo-labels, future weed forecast or architecture search is used.

The old A and new B are not a single-factor data-only ablation: training budget, source weights, class frequencies and independent validation selection differ. C changes architecture, initialization and encoder normalization together. D isolates the bundled augmentation recipe, not each augmentation's causal contribution. One seed and modest training exposure make the study exploratory; a negative result does not establish that a dataset is intrinsically useless.

Epoch selection maximizes weed F1 averaged over the two independent LCAS validation fields, using one central native 1024 px crop from every validation image. Ties retain earlier epochs. Eligible candidate selection also requires crop-to-weed FP no worse than A on that validation protocol. Full native validation images and final tests are post-lock diagnostics and cannot retroactively change checkpoint choice. Threshold remains0.5 everywhere; probabilities are uncalibrated. No final-test thresholds are fitted.

## Hardware and measured budget

Local Apple M3 Pro,18 GiB, Python3.13.2, PyTorch2.15.0, float32 MPS. [Measured throughput](../research/expansion/throughput.json): batch 8 forward/backward about0.162s for base24 U-Net and0.091s for ResNet18 U-Net, including optimizer updates after warmup. These synthetic tensors measure engineering throughput only. Validation, disk loading, device synchronization and checkpoint writes add overhead. Actual run/validation times and peak process/device memory are saved in each run report; driver allocations are not a continuously sampled peak.

The Mac had hundreds of GiB free before acquisition. A configured Gilbreth alias did not pass the read-only SSH probe. Modal's local profile CLI was available, but remote authentication/GPU availability was not established and no job was submitted. Local measured capacity was sufficient. **Paid compute cost: $0.** No external compute or collaborator data transfer occurred. Benchmark peak RSS is a process high-water mark; MPS driver allocation is a sampled separate quantity. Do not treat either as a Linux/Render memory guarantee.

## Reproduce

Use the repository environment (`pip install -e '.[demo,test,training-audit]'`), preserving original model/data outputs. Commands assume the prior audited WG/WeedMap cache is present; otherwise follow [the original acquisition guide](MULTI_DATASET_TRAINING.md). Network access and MPS must be available in the executing terminal.

```bash
# Fetch the research branch, then review the pinned catalog and rights.
git fetch origin
git switch feature/agriguard-dataset-expansion
git clone https://github.com/AgFood-Sensing-and-Intelligence-Lab/Weed-Datasets-Survey.git data/raw/weed-datasets-survey
git -C data/raw/weed-datasets-survey checkout ad1da4f2231df92b662d8d2bb040ed0c234f5cfa
python scripts/audit_weed_survey.py --fetch
python scripts/build_dataset_catalog.py
python scripts/acquire_expansion.py phenobench
python scripts/acquire_expansion.py lcas_carrots
python scripts/acquire_expansion.py lcas_onions
python scripts/acquire_expansion.py resnet18

git clone https://github.com/lameski/rgbweeddetection.git data/raw/carrotweed
git -C data/raw/carrotweed checkout 2220f89bcae92650090db8502c090740f72f241f
# CWFID is optional audit evidence and is never RGB training data.
git clone https://github.com/cwfid/dataset.git data/raw/cwfid
git -C data/raw/cwfid checkout 36290d0912a032f0bd1a5678ed55457ddafde217

python scripts/agriguard_expansion.py prepare
python scripts/benchmark_expansion.py
python scripts/run_expansion_study.py
python scripts/finish_expansion_evaluation.py
python scripts/diagnose_expansion_normalization.py
python scripts/report_expansion.py
```

The coordinator resumes completed stages, refuses overwriting experiments/tests, saves best weights/config/seed/manifests/provenance/history/time, and locks hashes before final tests. A partially interrupted training stage requires a new recorded run directory; optimizer-state resume is not implemented. To intentionally repeat training, copy the configuration into a new named run and document the seed/budget; do not replace locked artifacts or tune on final test results.

```bash
python scripts/agriguard_expansion.py train configs/expansion/B.json
python scripts/agriguard_expansion.py train configs/expansion/C.json
# D only when the recorded validation condition triggers.
python scripts/agriguard_expansion.py train configs/expansion/D.json
python -m pytest -q
```

Research model loading lives in `expansion_models.py`; the production `load_checkpoint`, model menu, bundled weight and Render configuration are unchanged. No new model is integrated merely because training completes. [Deployment decision](MODEL_DEPLOYMENT_DECISION.md).
