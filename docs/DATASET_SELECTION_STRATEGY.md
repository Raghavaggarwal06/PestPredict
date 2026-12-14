# Dataset selection strategy

**Study snapshot:** the later [existing-label follow-up](EXISTING_LABEL_IMPROVEMENT.md) adds WE3DS and new spatial/site splits. Its [measured results](EXISTING_LABEL_RESULTS.md) are separate. Carrot-Weed and LCAS carrots are training data in that follow-up; their original holdout results below remain historical evidence.

Protocol frozen December 13, 2026, before new validation/test predictions. [Machine-readable protocol](../research/expansion/protocol.json) and [complete catalog](WEED_DATASET_MASTER_AUDIT.md).

The objective is field transfer, not the largest patch count. The prior single-field improvement did not transfer to CoFly cotton: all existing models had less than 2% weed F1. Those CoFly outcomes have already been inspected and cannot become a new blind test merely by renaming a split.

## Selected roles

| Source | Acquisition | Role and actual images | Reason |
|---|---|---|---|
| WeedsGalore | Potsdam maize UAV, 4 dates | 104 original training scenes; original26/26 remain legacy holdouts | Preserve maize performance and original benchmark |
| WeedMap RedEdge | Rheinbach sugar beet UAV | All 557 valid tiles in training; all 5maps together | Different sensor, resolution and background; maps overlap |
| PhenoBench | Klein-Altendorf sugar beet UAV, 3 dates | 300 official-train images,100/date | Genuine aerial photographic RGB, expert crop/weed/background labels; no hidden-test data |
| LCAS CA17 | North Scarle carrots, ground cart | All 20 images in independent-field validation | Different crop, country, illumination and sensor; crop-harm checks |
| LCAS ON17 | South Scarle onions, ground cart | All 20 images in independent-field validation | A second validation field/crop; not another split of the carrot images |
| Carrot-Weed | Negotino carrots, ground phone | All 39 images in one fresh independent test component | New geographic/sensor collection, held out in full |
| CoFly | Greek cotton UAV | 201 previously inspected masks; legacy external diagnostic | Aerial transfer failure retained visibly; weed/nonweed only |

There are **961 training images and7,699 cached256 px patches**. Sampling mass is Potsdam0.5, WeedMap0.25 and PhenoBench0.25. Thus the two Bonn sources jointly receive0.5 rather than dominating because they have more patches. Positive patches receive only a bounded1.5 boost within their source. Training and validation counts are not farm counts.

We conservatively group WeedMap and PhenoBench into one Bonn-site component because exact historical plot identity is unresolved. There are three source campaigns but only **two conservative independent training site groups**. There are **two separate validation fields** and **one fresh ground-level test component**. CoFly adds one legacy aerial diagnostic field. No adjacent patches, overlapping maps, repeated dates or viewpoints cross the new field splits. The original WeedsGalore spatial holdouts are retained as legacy regression measurements, not independent-field validation.

All PhenoBench official validation and test images remain unused. Public train/val share a physical field, so using one for training and calling the other independent-field validation would be misleading. The selected300 images are determined solely by SHA256 of `42/date/filename`, taking100 per acquisition date. All 16 non-overlapping256 px windows per selected image are cached; there is no prediction-based sample choice.

## Independent validation and test limits

For affordable epoch selection, each LCAS validation image contributes its central native 1024 px crop, with probability blending at256/64. Full native images are scored only after checkpoint selection is locked. This samples the field through 40 correlated frames; it is not a whole-field spatial census. The same rule applies to every model.

Ground-camera validation/test data are deliberately **not training data** and are reported as a separate stress domain. Better ground performance does not establish better aerial performance. We attempted a separate Vietnamese rice aerial test, but its official public downloads returned403; no result is claimed. We have no fresh independently labeled Indiana corn/soybean UAV test and no basis for a deployment promotion.

## Exclusions and future priorities

Corn/soybean box datasets remain useful for future detection research or expert-assisted annotation, not as dense masks. CWFID is R/NIR/R, so it cannot be silently fed to RGB. MFWD is indoor phenotyping; classification sources cannot invent crop/soil truth. Unknown licenses, generated masks, partial annotations and synthetic data are excluded from expert test truth.

A meaningful next acquisition is at least three independent Indiana corn and three soybean fields, spanning early/late stages, soils, dates and cameras. Obtain blinded expert crop/weed/soil/uncertain masks and field/session identifiers. Reserve entire fields for validation and final testing before adaptation. The 25 existing private collaborator regions remain unlabeled and permission restricted; neither crop rows nor green appearance are labels.
