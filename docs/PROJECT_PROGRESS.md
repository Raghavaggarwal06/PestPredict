# Project progress — December 3, 2026

This inventory records implemented behavior, not planned product claims. The complete product is on `feature/competition-ready-mvp` in [PR #1](https://github.com/Raghavaggarwal06/PestPredict/pull/1). The initial main branch contains policy files pending review/merge. No teammate commits were replaced during the handoff.

| Component | Delivered and verified | Boundary / unfinished work |
|---|---|---|
| Data preparation | Official WeedsGalore splits preserved before padding/tiling; band validation; label mapping; manifests and split hashes | One field; no new independent labeled field integrated |
| Model training | From-scratch RGB U-Net; weighted cross entropy + weed Dice; seeded augmentation; validation checkpoint selection | No retraining during product/handoff work; no challenger trained |
| Evaluation | Full 26-scene pixel-count aggregation, per-scene errors, confusion matrix and saved provenance | Not Indiana, independent-field or plant-count accuracy |
| Raster inference | CPU/MPS selection, overlap blending, windowed reads and disk-backed accumulation | No CUDA selection, job resume or automatic recovery from device failures |
| Validity | Alpha/nodata/dataset masks, finite checks, exact crop transforms; opaque zero-valued RGB retained with alpha | Radiometry, species interpretation and positional accuracy require field validation |
| GIS | Metric area/filter/buffer/gap merge; boundary/exclusion clipping; WGS84 candidate GeoJSON | Full one-band mask read for vectorization; no operational prescription/dose |
| Application | Six public pages, upload preflight, real progress, saved predictions, threshold review, downloads | No manual polygon drawing, multiuser authentication, cloud job queue or aircraft control |
| Map | Offline canvas, zoom/pan, toggles, pixel softmax and candidate inspection | Bounded preview; up to 1,000 simplified display features; exports retain full geometry |
| Public demo | Three licensed real UAV examples, baseline checkpoint, predictions, synthetic GIS fixture and actual screenshots | Synthetic reference geometry is never presented as model validation |
| Dhyan integration | 25 saved 512×512 DJI M3M RGB regions, frozen inference at 0.5, geographic candidates and separate blinded kit | Private, unlabeled, no Indiana accuracy; publication/display rights unconfirmed |
| Engineering | 46 tests including hosted policy checks, Ruff, compilation, CPU/hosted smoke, browser QA, privacy checks and Linux CI | Windows instructions are documented but not locally executed; no formal type-check gate |
| Shared website | Live free Render service with small-image CPU analysis, isolated session files and candidate export | Limited capacity; idle wake-up; no confidential farm imagery or durable storage |
| Handoff | README, architecture, dataset/development guides and plain-language team guide | Private files are intentionally absent from a clone |

## Existing measured evidence

Weed precision **76.33%**, recall **87.58%**, F1 **81.57%**, IoU **68.87%**, threshold 0.5. The original model was selected at epoch 19 by validation loss. Results cover 104/26/26 source-scene training/validation/test partitions from **ONE German maize field**, with 9,360,000 valid test pixels. They are not independent acquisition-session or Indiana-field results.

The checkpoint matches the original benchmark identifier. [Metrics](../results/test/metrics.json), [run record](../results/unet_rgb/run.json), [model card](MODEL_CARD.md) and [evaluation](EVALUATION.md) retain the evidence. Earlier 18/38-test counts describe historical milestones; the expanded hosting suite has 46 tests. [QA_REPORT.md](QA_REPORT.md) retains original executed product checks; [DEPLOYMENT.md](DEPLOYMENT.md) records live website verification. Current PR checks show the newest revision's actual status.

The private integration was checked against local selection/demo metadata and saved file presence for this handoff: 25 regions, the same checkpoint hash, fixed threshold 0.5, saved geographic verification flags and 25 blank annotation entries. Only nonidentifying status is recorded here. No private imagery was reopened for a new field-wide run, published or used to calculate accuracy.

## Handoff verification executed

On December 2, the existing development environment passed dependency consistency (`pip check`), Ruff lint/format, byte compilation, all **38 tests** and the actual CPU public-scene/synthetic-GIS smoke. All repository-relative Markdown links in the intended publication set resolved. Original checkpoint, benchmark JSON and baseline configuration hashes remained unchanged.

The bundled checkpoint was also reevaluated on **all 26 original held-out scenes**, using existing local public data and the documented evaluator at threshold 0.5 on CPU, with results written into a separate temporary directory. Model identity, 9,360,000 valid pixels and every pooled confusion count matched the original report **exactly**. This reproduces the existing one-field result; it is not a new independent-field benchmark. No raw dataset was downloaded again and no model was retrained.

The pushed handoff revision `a25d3fb` was then cloned **from GitHub** into a fresh temporary checkout with neither `.private/` nor `data/raw/`. A newly created Python 3.13 virtual environment installed `.[demo,test]` successfully and passed `pip check`, Ruff lint/format, compilation, **38 tests**, the public inference/GIS smoke, the 132-file publication audit and the documented public-scene prediction command. Streamlit started on loopback and its health endpoint returned `ok`. Real Chrome completed inference, threshold review, map interaction and a validated synthetic-reference GeoJSON download, with external browser requests blocked and no JavaScript errors. Temporary QA screenshots remained in that separate checkout; private imagery was not used.

Both hosted Linux CPU checks for that handoff revision passed: [pull-request CI](https://github.com/Raghavaggarwal06/PestPredict/actions/runs/46953347651) and [push CI](https://github.com/Raghavaggarwal06/PestPredict/actions/runs/46953328580). This final verification paragraph changes documentation only. Windows setup and a new training run were not executed; the existing training procedure and actual original run are documented rather than presented as new experiments. The official WeedsGalore repository, paper and GFZ data-rights links were also reopened successfully; relative documentation links were checked against tracked files.

## Priorities before December 6

The [live teammate website](https://pestpredict-team-demo.onrender.com/) was verified through HTTPS health checks, actual frozen-model inference, threshold review, probability-map rendering and a four-polygon synthetic-reference GeoJSON download. No private data were uploaded. Provider clarification now identifies the private crop as corn/maize; per-pixel labels and display/redistribution permissions remain outstanding. The tool identifies current-image pixels and does not forecast future weeds.

1. Aryan clones the product branch, runs the public smoke/app, and rehearses the [3–5 minute script](DEMO_SCRIPT.md) on the presentation computer.
2. Confirm public sample attribution, explain same-field benchmark limits and clearly distinguish synthetic reference GIS from predictions. Keep a downloaded public GeoJSON and screenshots for fallback.
3. Seek Dr. Dhyan's explicit usage/competition-display reply and expert pixel labels. The crop is now provider-reported corn/maize, which does not establish accuracy or sharing rights. Use only the public demo while permission is unconfirmed.
4. Aryan helps define blinded expert labels, uncertain areas, minimum weed size and acceptable operator error; reserve independent fields before any adaptation.
5. Review the PR and merge through the team's chosen workflow. Licensing remains undecided; a public push does not choose an open-source license.

## Subsequent development

Build an expert-label importer/evaluator, collect independent fields and surveyed positional checks, then test transfer/adaptation using fixed splits. Only one future challenger is shortlisted: an RGB U-Net with a pretrained ResNet18 encoder. It has not been trained or shown to improve results. Calibrated probability, field-level uncertainty, efficient GIS vectorization, auditable manual editing and verified machine imports follow demonstrated need. No herbicide saving, vendor compatibility or commercial readiness is established.
