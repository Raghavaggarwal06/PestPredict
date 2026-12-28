# Product requirements and acceptance

## User and intended decision

An agronomist or operator needs to review automatic crop/weed segmentation and geographic candidate areas before deciding whether further ground inspection or treatment planning is appropriate. The current product is a **local research workspace**, not a commercial agronomic service or autonomous spraying system.

## P0 implemented scope

| Requirement | Acceptance / verification |
|---|---|
| Clean-checkout public demo | Committed attributed scenes, small frozen checkpoint and synthetic GIS fixture; CPU smoke test |
| Automatic analysis | No positive/negative clicks; actual tiled inference, bounded progress and saved outputs |
| Clear review | Original/overlay comparison, probability heatmap, separately labeled prediction versus candidate coverage |
| Map interaction | Offline canvas zoom, pan, keyboard controls, layer toggles and candidate inspection; real browser QA |
| Geographic integrity | Preserve CRS/window affine; no GPS for nongeoreferenced scenes; meter areas and WGS84 exports |
| Zone refinement | Minimum region area, buffer, explicit gap-closing rule, field boundary and no-treatment uploads |
| Evidence | Published complete-test metrics, confusion counts, truth/prediction/error panels and one-field caveat |
| Privacy | Private view hidden by default, explicit local opt-in, no external map services, ignored private outputs |
| Reliability | Header preflight, upload/pixel/disk limits, missing-checkpoint and invalid-geometry errors, CPU CI |

## P1 decisions

Research competitor workflows and model alternatives; retain a single baseline until an independently labeled comparison is possible. A ResNet18-encoder U-Net is the sole shortlisted future challenger. No experiment is represented as completed here.

## Explicit exclusions

No dose recommendations, spraying execution, implement-width optimization, flight control, validated DJI/Hylio prescription import, proof of herbicide savings, calibrated uncertainty, independent-field benchmark, cloud deployment or private imagery publication. Manual polygon drawing/editing and surveyed positional validation remain future work; supplied boundaries/exclusions can already be applied.

## Safety of interpretation

1. Model-positive pixel: algorithm output.
2. Candidate treatment zone: algorithm output after review settings.
3. Operator-approved application prescription: a separate validated workflow **not implemented**.

No UI control changes a published test score. Synthetic-reference GIS operations must remain visibly distinguishable from model predictions. Permission to inspect private data is not permission to publish it.
