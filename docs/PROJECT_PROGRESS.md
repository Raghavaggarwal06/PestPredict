# Project progress — December 13, 2026

## December 13 follow-up — training with existing expert labels

Completed four seeded local runs using published expert masks, without requesting new annotation: corn-only ResNet18 U-Nets with 256/512 context, plus two six-source transfer runs. Full-image validation, fixed 0.5 thresholds, buffered spatial regions, image-overlap audits and a reserved WE3DS 2021 acquisition site replace the earlier central-only selection shortcut. Methods were pushed as `d22bbe7` before that site was scored. Training took **86.8 minutes on M3 Pro MPS**, with no paid compute.

The validation-selected fixed corn ensemble reaches **86.54% F1 / 76.27% IoU**, versus **85.35% / 74.45%** for the previous corn-only model, with **85,419 FP / 52,836 FN pixels**. This is a retrospective spatial holdout within one German field. The selected transfer diagnostic scores **65.66% F1** on the reserved same-farm ground-camera site versus **27.43%**, but crop→weed FP remains **13.02%**. Secondary T512 scores 69.81% there; it was not selected by validation. Both mixtures fail the full validation crop-harm constraints.

The native WeedMap aerial collection diagnostic regresses (**33.30% vs 50.00% F1**); an explicitly post-hoc replay of the already-locked GSD policy also regresses (**29.91%**). All failures remain reported. Possible WeedMap/PhenoBench site overlap prevents calling that transfer test independent-site evidence. Carrot-Weed/LCAS carrots are now training data; their old holdout roles are retired, and CoFly uses buffered within-field splits.

**147 local tests pass**, alongside the methods commit's Linux CI, original inference/GIS and hosted UI smoke checks. Original benchmark/model/config hashes remain unchanged. A separate local-only gallery compares the existing research baseline and selected corn ensemble on the 25 saved private crops; 50 probability/mask/GeoJSON outputs pass geography/validity checks, and the blinded annotation package is unchanged. Private predictions remain unverified, with no accuracy claim, imagery/coordinate upload or model deployment.

[Methods and commands](EXISTING_LABEL_IMPROVEMENT.md) · [Complete results and limits](EXISTING_LABEL_RESULTS.md) · [Numerical evidence](../research/improvement/summary.json). Further research should address aerial sensor/crop domain shift using published labels and validation-only decisions, reserving a new public labeled site before fitting. New human annotation is not a prerequisite for that research; private-field accuracy still has no reference labels.

## December 13 — AgriGuard research expansion

The [complete survey audit](WEED_DATASET_MASTER_AUDIT.md) and109-row reference catalog cover every supplied entry plus the current linked aggregate and a separate inaccessible rice fallback. Three-source UAV training, a pretrained ResNet18 U-Net and one validation-triggered augmentation experiment were executed locally. Training consumed35.3 minutes on M3 Pro MPS with no paid compute. The newly held-out ground collection exposes a clear failure: selected research D weedF1 is1.47%, versus10.56% for the previous WG-only model. All new models underperform that model on this collection. Full-image validation also exposes crop harm that the central-crop rule missed.

[All model/field results](MODEL_BENCHMARKS.md) and [limitations](GENERALIZATION_EVALUATION.md) retain the failures. The [deployment decision](MODEL_DEPLOYMENT_DECISION.md) keeps the original default and existing live app unchanged; no new weights, raw data or coordinates are uploaded. That earlier study identified the need for stronger independent-field evidence. The follow-up above proceeds with published labels while private annotation remains unavailable.


This inventory records implemented behavior, not planned product claims. The complete product is on `feature/competition-ready-mvp` in [PR #1](https://github.com/Raghavaggarwal06/PestPredict/pull/1). The initial main branch contains policy files pending review/merge. No teammate commits were replaced during the handoff.

## Completed multi-dataset research

Research branch **`feature/multi-dataset-model`**, [draft PR #7](https://github.com/Raghavaggarwal06/PestPredict/pull/7). Training, full evaluation and engineering checks were executed locally; this did not update Render or promote a new default. The original benchmark and weights remain unchanged.

| Model | Original maize test F1 / IoU | Independent cotton-field F1 / IoU |
|---|---:|---:|
| Original A | 81.57% / 68.87% | 1.76% / 0.89% |
| B: improved recipe | 85.35% / 74.45% | 1.89% / 0.95% |
| C: combined from scratch | 81.75% / 69.14% | 1.63% / 0.82% |
| C2: combined replay | 85.39% / 74.50% | 1.72% / 0.87% |

The larger recipe improves the original-field result, but all independent-field weed F1 scores are below 2%. Adding WeedMap did not demonstrate useful generalization. C2's original-field F1 differs from B by only +0.04 percentage points and its external F1 is lower. All candidates failed the predefined promotion gate; real local and hosted model menus retain only the original model.

- Original WeedsGalore split: **104 train / 26 validation / 26 test**, unchanged.
- WeedMap: **557 valid RGB tiles from five overlapping maps**, all in one training component; no independent map test score. Indexed crop encoding and coverage-mask polarity were verified and corrected before training.
- CoFly: **201 expert-masked images from one entire unseen cotton field**, binary evaluation only; **165 unmasked images unused**. Crop and soil are inseparable in its labels.
- Local Apple M3 Pro MPS training/validation: **20.66 min B**, **20.64 min C**, **7.01 additional min C2**. CPU evaluation used the same fixed 0.5 operating point for all models.
- **121 tests**, inference/GIS and Streamlit smoke, lint/format, original-artifact hashes and publication checks passed. Both Linux checks passed for study commit `3ffb617`: [push](https://github.com/Raghavaggarwal06/PestPredict/actions/runs/48393390414), [PR](https://github.com/Raghavaggarwal06/PestPredict/actions/runs/48393549104).

[Full results and confusion counts](MODEL_COMPARISON.md) · [Reproduction and training logs](MULTI_DATASET_TRAINING.md) · [Dataset mappings, splits and rights](DATASET_INTEGRATION.md). New weights and image comparisons stay local. Combined-data commercial/redistribution rights remain unresolved, and no Indiana accuracy is established.

## Product status

| Component | Delivered and verified | Boundary / unfinished work |
|---|---|---|
| Data preparation | Official WeedsGalore splits preserved before padding/tiling; band validation; label mapping; manifests and split hashes | Original benchmark remains one field; the separate research study adds a fully held-out cotton-field binary test |
| Model training | From-scratch RGB U-Net; weighted cross entropy + weed Dice; seeded augmentation; validation checkpoint selection | Original product/handoff preserved; B/C/C2 trained separately and all failed promotion |
| Evaluation | Full 26-scene pixel-count aggregation, per-scene errors, confusion matrix and saved provenance | Original score is not independent-field accuracy; separate CoFly results remain below 2% F1; no Indiana or plant-count accuracy |
| Raster inference | CPU/MPS selection, overlap blending, windowed reads and disk-backed accumulation | No CUDA selection, job resume or automatic recovery from device failures |
| Validity | Alpha/nodata/dataset masks, finite checks, exact crop transforms; opaque zero-valued RGB retained with alpha | Radiometry, species interpretation and positional accuracy require field validation |
| GIS | Metric area/filter/buffer/gap merge; boundary/exclusion clipping; WGS84 candidate GeoJSON | Full one-band mask read for vectorization; no operational prescription/dose |
| Application | Six public pages, upload preflight, real progress, saved predictions, threshold review, downloads | No manual polygon drawing, multiuser authentication, cloud job queue or aircraft control |
| Map | Offline canvas, zoom/pan, toggles, pixel softmax and candidate inspection | Bounded preview; up to 1,000 simplified display features; exports retain full geometry |
| Public demo | Three licensed real UAV examples, baseline checkpoint, predictions, synthetic GIS fixture and actual screenshots | Synthetic reference geometry is never presented as model validation |
| Dhyan integration | 25 saved 512×512 DJI M3M RGB regions, frozen inference at 0.5, geographic candidates and separate blinded kit | Private, unlabeled, no Indiana accuracy; publication/display rights unconfirmed |
| Engineering | 121 tests including data leakage, model selection and hosted policy checks, Ruff, compilation, CPU/hosted smoke, browser QA, privacy checks and Linux CI | Windows instructions are documented but not locally executed; no formal type-check gate |
| Shared website | Live free Render service with small-image CPU analysis, isolated session files and candidate export | Limited capacity; idle wake-up; no confidential farm imagery or durable storage |
| Handoff | README, architecture, dataset/development guides and plain-language team guide | Private files are intentionally absent from a clone |

## Existing measured evidence

Weed precision **76.33%**, recall **87.58%**, F1 **81.57%**, IoU **68.87%**, threshold 0.5. The original model was selected at epoch 19 by validation loss. Results cover 104/26/26 source-scene training/validation/test partitions from **ONE German maize field**, with 9,360,000 valid test pixels. They are not independent acquisition-session or Indiana-field results.

The checkpoint matches the original benchmark identifier. [Metrics](../results/test/metrics.json), [run record](../results/unet_rgb/run.json), [model card](MODEL_CARD.md) and [evaluation](EVALUATION.md) retain the evidence. Earlier 18/38-test counts describe historical milestones; the earlier hosting suite had 46 tests; the December 9 study suite has 121. [QA_REPORT.md](QA_REPORT.md) retains original executed product checks; [DEPLOYMENT.md](DEPLOYMENT.md) records live website verification. Current PR checks show the newest revision's actual status.

The private integration was checked against local selection/demo metadata and saved file presence for this handoff: 25 regions, the same checkpoint hash, fixed threshold 0.5, saved geographic verification flags and 25 blank annotation entries. Only nonidentifying status is recorded here. No private imagery was reopened for a new field-wide run, published or used to calculate accuracy.

## Historical December 2 handoff verification

On December 2, the existing development environment passed dependency consistency (`pip check`), Ruff lint/format, byte compilation, all **38 tests** and the actual CPU public-scene/synthetic-GIS smoke. All repository-relative Markdown links in the intended publication set resolved. Original checkpoint, benchmark JSON and baseline configuration hashes remained unchanged.

The bundled checkpoint was also reevaluated on **all 26 original held-out scenes**, using existing local public data and the documented evaluator at threshold 0.5 on CPU, with results written into a separate temporary directory. Model identity, 9,360,000 valid pixels and every pooled confusion count matched the original report **exactly**. This reproduces the existing one-field result; it is not a new independent-field benchmark. No raw dataset was downloaded again and no model was retrained.

The pushed handoff revision `a25d3fb` was then cloned **from GitHub** into a fresh temporary checkout with neither `.private/` nor `data/raw/`. A newly created Python 3.13 virtual environment installed `.[demo,test]` successfully and passed `pip check`, Ruff lint/format, compilation, **38 tests**, the public inference/GIS smoke, the 132-file publication audit and the documented public-scene prediction command. Streamlit started on loopback and its health endpoint returned `ok`. Real Chrome completed inference, threshold review, map interaction and a validated synthetic-reference GeoJSON download, with external browser requests blocked and no JavaScript errors. Temporary QA screenshots remained in that separate checkout; private imagery was not used.

Both hosted Linux CPU checks for that handoff revision passed: [pull-request CI](https://github.com/Raghavaggarwal06/PestPredict/actions/runs/46953347651) and [push CI](https://github.com/Raghavaggarwal06/PestPredict/actions/runs/46953328580). This final verification paragraph changes documentation only. Windows setup and a new training run were not executed; the existing training procedure and actual original run are documented rather than presented as new experiments. The official WeedsGalore repository, paper and GFZ data-rights links were also reopened successfully; relative documentation links were checked against tracked files.

## Historical competition priorities for December 6

The [live teammate website](https://pestpredict-team-demo.onrender.com/) was verified through HTTPS health checks, actual frozen-model inference, threshold review, probability-map rendering and a four-polygon synthetic-reference GeoJSON download. No private data were uploaded. Provider clarification now identifies the private crop as corn/maize; per-pixel labels and display/redistribution permissions remain outstanding. The tool identifies current-image pixels and does not forecast future weeds.

1. Aryan clones the product branch, runs the public smoke/app, and rehearses the [3–5 minute script](DEMO_SCRIPT.md) on the presentation computer.
2. Confirm public sample attribution, explain same-field benchmark limits and clearly distinguish synthetic reference GIS from predictions. Keep a downloaded public GeoJSON and screenshots for fallback.
3. Seek Dr. Dhyan's explicit usage/competition-display reply and expert pixel labels. The crop is now provider-reported corn/maize, which does not establish accuracy or sharing rights. Use only the public demo while permission is unconfirmed.
4. Aryan helps define blinded expert labels, uncertain areas, minimum weed size and acceptable operator error; reserve independent fields before any adaptation.
5. Review the PR and merge through the team's chosen workflow. Licensing remains undecided; a public push does not choose an open-source license.

## Subsequent development

Build an expert-label importer/evaluator, collect independent fields and surveyed positional checks, then test transfer/adaptation using fixed splits. The compact U-Net B/C/C2 experiments above are complete. A separate pretrained-ResNet18-encoder challenger remains untrained; its performance must not be inferred from these runs. Further architecture or radiometric adaptation should use new training/validation fields and reserve an untouched evaluation field, rather than tune on the now-inspected CoFly test. Calibrated probability, field-level uncertainty, efficient GIS vectorization, auditable manual editing and verified machine imports follow demonstrated need. No herbicide saving, vendor compatibility or commercial readiness is established.
