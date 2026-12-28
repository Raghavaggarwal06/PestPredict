# Data card

## Public real data

WeedsGalore is a GFZ-authored maize UAV dataset with aligned R/G/B/NIR/RE channels, pixel crop/weed species labels, and repeat observations at four 2023 dates from one German field. The pipeline preserves official spatial groups before patching: 104/26/26 train/validation/test scenes, each 600×600. Species values 2–5 are combined to weed=2; background=0 and crop=1 remain distinct. Padding/nodata use ignore=255.

Data license is **CC BY 4.0**, distinct from upstream code license. Three adapted test scenes and their legitimate masks are deliberately included as small public samples. Source citations, changes and full license are documented in [samples/README.md](../samples/README.md) and [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md). No geographic coordinates are assigned to those raw scene crops.

## Synthetic fixtures

Original deterministic RGB shapes and semantic reference masks exercise geographic processing with arbitrary test coordinates. They are not observations of a real farm, and synthetic reference polygons are not model detections. No agricultural accuracy is inferred from them.

## Private data

A separately supplied DJI M3M collection has RGB/multispectral imagery and actual spatial metadata but no verified weed labels or confirmed publication permissions. The provider has reported corn/maize through the project owner; the saved-window view does not independently verify plant labels or Indiana generalization. Row pattern is an annotation cue, not ground truth. The data are excluded from Git and default public navigation. Blank templates remain unannotated, not weed-free labels. Private identifiers, coordinates, detailed audit records and imagery remain in ignored local storage.

## Bias and leakage

One-field benchmarks share weather, soil, management, sensor and acquisition dates. Raw/processed views, repeat flights and multizoom tiles must not be split independently. Adjacent pixels are not independent field replicates. A public demonstration subset is not a new test set and cannot replace full-set evaluation.

See [dataset audit](DATASET_AUDIT.md), [integration decisions](DATASET_DECISIONS.md) and [limitations](LIMITATIONS.md). No additional large dataset or private imagery was published for this release.
