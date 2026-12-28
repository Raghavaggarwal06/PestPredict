# Public-safe sample bundle

This directory makes the app and CPU smoke demo work from a clean checkout. It contains no private farm imagery or Dhyan-derived data.

| Assets | Source and rights | What they demonstrate |
|---|---|---|
| `weedsgalore/2023-06-15_0735/` | Celikkan et al. / GFZ, CC BY 4.0 | Dense late-season real UAV scene |
| `weedsgalore/2023-06-06_0736/` | Same source/license | Real maize/mixed vegetation scene |
| `weedsgalore/2023-05-25_0170/` | Same source/license | Difficult early-season real scene |
| `synthetic/` | Original deterministic code fixture; repository licensing status applies | Invented crop/weed shapes and arbitrary geographic geometry, NOT real field validation |
| `model/unet_rgb.pt` | Project-trained baseline; original model licensing undecided | Small frozen epoch-19 weights, not a third-party pretrained download |
| `predictions/` | Actual baseline inference on the assets above | Saved probability maps, masks and overlays; no fabricated predictions |

Real images are uint16 RGB, 600×600, with **no CRS**. Do not assign invented GPS coordinates to them. Their PNGs are display-stretched; the model receives original uint16 values / 65,535. Ground truth is background=0, crop=1, merged weed=2. All three examples belong to the already published held-out test list; they are not new independent tests and were not used to choose a new model.

Synthetic imagery is 512×512 uint8 with a deliberately arbitrary EPSG:32616 affine. Its reference mask is generated from geometric ellipses. **The model predicts no positive pixels on this fixture at 0.5. That honest empty model result is retained.** To exercise nonempty GIS operations, choose “Synthetic reference mask (GIS test only)” in Treatment Zones. Those polygons are explicitly tagged `source_kind=synthetic_reference`, not model detections. This is never counted as agricultural accuracy.

`predictions/` outputs use the same frozen weights, class mapping, normalization and 0.5 threshold as the baseline. Host paths have been replaced with portable source references. The bundled checkpoint SHA256 is `98a30904d5ce0a00cb0acfec768616707ed200604d758c440c2de63301de88cd`.

See [third-party attribution](../THIRD_PARTY_NOTICES.md) and the [full CC BY 4.0 data license](LICENSE-CC-BY-4.0.txt). Source: [official GFZ data](https://doidata.gfz.de/weedsgalore_e_celikkan_2024/), [paper](https://arxiv.org/abs/2502.13103). Adaptations: spectral stacking, species merging, display stretch, model predictions and UI screenshots. No author endorsement is implied.

Rebuild only when original public data are present locally: `python scripts/build_public_samples.py`. This script is restricted to the known public source layout and does not read the private collection. Routine users need only run the app; the committed samples and small checkpoint are ready.
