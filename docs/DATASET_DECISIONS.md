# Dataset decisions — current research and historical preparation

## December 9 update — supersedes the historical decisions below

WeedMap RedEdge and CoFly were downloaded, verified and integrated into the research workflow. WeedMap contributes **557 valid RGB training tiles**; all five maps form one repeated-content component and are never split between train/test. CoFly contributes **201 fully held-out expert masks** for binary evaluation, with no separate crop/soil supervision; its 165 unmasked images are unused. WeedsGalore's original **104/26/26** split remains unchanged. DRONEWEED remains classification data rather than verified segmentation ground truth.

The completed B/C/C2 runs improved the original-field benchmark but did not demonstrate useful independent-field generalization: every model's CoFly weed F1 is below 2%. No new model passed promotion. Rights and use remain separate: combined weights stay local under unresolved WeedMap redistribution/commercial scope; no raw data or private imagery were published.

[Actual integration, class mappings and rights](DATASET_INTEGRATION.md) · [Measured results](MODEL_COMPARISON.md) · [Executed training commands](MULTI_DATASET_TRAINING.md).

## Historical December 1 preparation decisions

Rechecked December 1, 2026, using the [original audit](DATASET_AUDIT.md), official sources and fresh Zenodo API manifests. No additional large dataset was downloaded.

| Source | Current evidence / risk | Decision |
|---|---|---|
| [WeedsGalore](https://github.com/GFZ/weedsgalore) | Pixel crop/weed masks, RGB/MSI, moderate labeled download, CC BY 4.0; single maize field with repeat dates and spatial group split | Retain training/evaluation baseline; redistribute only three attributed small public scenes |
| [WeedMap](https://projects.asl.ethz.ch/datasets/weedmap-2018/) | Aerial sugar beet, pixel labels, multispectral orthomosaics; current archive/license access not fully verified | Useful future transfer candidate; no archive integration or new score |
| [Zenodo 15826915](https://zenodo.org/records/15826915) | API title CampanetaWeeds1; 37.90 GB archive; orchard RGB/MSI and detection boxes, no verified exact weed silhouettes | Do not download/integrate for this segmentation release |
| [Zenodo 17214769](https://zenodo.org/records/17214769) | API title CampanetaWeeds2; 41.88 GB archive; same box-vs-mask limitation | Same decision; do not infer contents from record number |
| [CoFly-WeedDB](https://zenodo.org/records/6697343) | Cotton UAV RGB, expert LabelMe boundaries, CC BY 4.0; raw mission overlap/independence needs audit | Promising labeled transfer test after grouping/provenance check, not downloaded |
| [DRONEWEED publication](https://pmc.ncbi.nlm.nih.gov/articles/PMC11719326/) | Classification/specimen crops from boxes, no verified pixel masks; data README license unresolved | Not segmentation ground truth; no integration |
| [PhenoBench](https://www.phenobench.org/dataset.html) | UAV sugar-beet semantics/instances, acquisition dates, hidden test design includes unseen fields; 7.6 GB labeled archive; official page states CC BY-SA 4.0 | Strong future cross-crop evaluation candidate. Check archive-level rights and partial-object class definitions before reuse; no redistribution/download here |
| [CropAndWeed](https://github.com/cropandweed/cropandweed-dataset) | Semantic masks and boxes, rich categories and session IDs; non-UAV domain differs | Useful diversity research, but verify exact variant, session split and image/data license separately from utility code before integration |
| Private Dhyan collection | Independently supplied RGB/MSI, no expert weed labels; permissions unconfirmed | Local opt-in saved-region inference only; no public imagery, metadata, training or benchmark |

Primary metadata was inspected for PhenoBench and CropAndWeed, not their complete archives. No dataset is represented as downloaded/validated merely because it has an accessible website. Geographic metadata must come from each actual raster, not approximate paper coordinates.

The public sample bundle is a **distribution/UX improvement**, not an ML experiment. Synthetic geometry provides GIS test coverage only. The existing benchmark remains unchanged. Highest-value next data work: obtain permission and blinded expert labels, then collect separate training/validation/test fields for an honest independent transfer evaluation.
