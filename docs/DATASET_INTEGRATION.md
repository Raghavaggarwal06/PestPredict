# Multi-dataset integration audit

Audited December 9, 2026. This supersedes the future-work decisions in [DATASET_DECISIONS.md](DATASET_DECISIONS.md) for this experiment only. Original data, checkpoints and metrics remain preserved. Numerical evidence, exact relative-path manifests and checksums are in [research/multidata](../research/multidata/).

## Sources and actual contents

| Source | Verified local contents | Supervision and decision |
|---|---|---|
| [WeedsGalore](https://github.com/GFZ/weedsgalore) | 156 labeled 600×600 scenes; aligned R/G/B/RE/NIR PNGs, RGB uint16; maize, one German field, four dates; approximately 2.5 mm/pixel | Original 104/26/26 source-scene split preserved; RGB training and three-class evaluation |
| [WeedMap / current ETH repository](https://doi.org/10.3929/ethz-c-000788571) | Official RedEdge tile bundle acquired with archive-member CRC verification; five maps, 970 tile positions, 557 with coverage; aligned 480×360 uint8 R/G/B, additional NIR/RE and composites; sugar beet, Rheinbach campaign, approximately 9.4–10.7 mm/pixel | Crop/weed/soil color annotations usable after coverage and encoding audit; all maps kept in one training overlap component |
| [CoFly-WeedDB, Zenodo 6697343](https://zenodo.org/records/6697343) | Official archive MD5 verified; 366 uint8 RGB images at 1280×720, 201 expert masks in `labels_1d`, color annotations and overlays; one Greek cotton field/flight | Three weed species versus a nonweed class containing both cotton and soil. No separate crop mask. All 201 masked images are external binary evaluation only; 165 unmasked images unused |
| [Supporting article, PMC11719326](https://pmc.ncbi.nlm.nih.gov/articles/PMC11719326/) | DRONEWEED: maize/tomato specimen classification images from Spain; distinct from CoFly | Not three-class pixel segmentation truth. No training labels invented from classification categories |

WeedMap's older robotics download server timed out; the current ETH Research Collection API supplied its tile archive. Only the 638 MB nested RedEdge ZIP was retrieved from the 2.29 GB tile container using verified byte ranges. Full orthomosaics and the Sequoia archive were not downloaded. Sequoia's R/G/RE/NIR channels lack blue; CIR is not RGB. A separate four-band model would require its own matched sensor/preprocessing experiment and field split; it is not silently fed to the deployed RGB model.

Sensors are DJI P4 Multispectral for WeedsGalore, MicaSense RedEdge-M for the selected WeedMap RGB subset, and DJI Phantom 4 Pro RGB for CoFly. WeedsGalore merges amaranth, barnyard grass, quickweed and other-weed labels; see the preserved [source audit](DATASET_AUDIT.md). WeedMap supplies a merged weed class, not per-pixel weed species; no species labels are invented. CoFly distinguishes Johnson grass, purslane and field bindweed, which are merged only for the external weed/nonweed task.

WeedMap's paper describes three physical fields across two campaigns, not eight independent fields. Our RGB subset is from the Rheinbach campaign. We do not count its five maps as five independent fields. CoFly filenames contain public flight metadata, but precise coordinates and original coordinate-bearing filenames are omitted from public evidence. Its distributed GSD is not guessed from flight height or the original camera specification.

## Annotation defects found and resolved

The archived WeedMap README says indexed crop=1 and non-class=10000. In the actual bundle every green crop annotation uses index **10000**. ETH's own `redEdge_from_tile_to_ortho_ground_truth.m`, in its [scripts archive](https://www.research-collection.ethz.ch/server/api/core/bitstreams/078a6326-2275-49f4-9a45-a1146c4501bb/content), explicitly documents that export bug and converts 10000 to crop=1. This experiment uses the independently documented color annotation palette: black background, green crop, red weed. These are **annotation colors**, not inferred vegetation labels.

The coverage-mask polarity is also inverted relative to the README: actual **0 = valid, 255 = invalid**. Across all 970 positions, zero-valued coverage agrees exactly with the nonblack RGB footprint. There are 946 annotated vegetation pixels outside that footprint; these are ignored. All-black annotation PNGs may be stored as grayscale; decoding their annotation colors as RGB preserves their black class. Unknown colors/IDs and unexpected coverage encodings raise errors.

Unified supervised classes are 0 soil/background, 1 crop, 2 weed, 255 ignore. WeedsGalore IDs 2–5 merge to weed, 0/1 retain their meanings. The explicit WeedMap indexed fallback maps its author-confirmed 10000 export bug to crop. CoFly's 0 is **not** mapped to soil in the supervised loader: its 1/2/3 merge only in the separate binary evaluation task, and crop/mean-three-class IoU remain unavailable.

## Leakage audit and final split

[Image-only overlap evidence](../research/multidata/overlap_audit.json) uses native tile ordering from ETH's reconstruction script, half-resolution RGB overviews, SIFT ratio tests and RANSAC homography checks. For example, maps 002/003 share 3,906 inliers, and 003/004 share 1,056. The five maps form a connected repeated-content component. Their nominal train/test map IDs are therefore unsuitable for the leakage-controlled experiment requested here.

| Dataset | Training | Validation | Test |
|---|---:|---:|---:|
| WeedsGalore | 104 scenes | 26 scenes | Original 26 scenes |
| WeedMap RedEdge | All 557 valid tiles from maps 000–004 | 0 | 0; no independent RGB holdout |
| CoFly | 0 | 0 | All 201 expert-masked images; entire source field unseen |

The loader refuses old WeedMap manifests that split these maps. Scene IDs, content hashes and declared spatial/acquisition components cannot cross splits. WeedsGalore's original spatial split shares one physical field/acquisition conditions; preserving it does not make it independent-field validation. CoFly images can overlap each other within its entirely withheld field: metrics count image pixels, not unique physical ground or 201 independent farms. No test thresholds, pseudo-labels, random overlapping-patch splits or private Dhyan labels are used.

## Preprocessing, rights and availability

Channel order is genuine R/G/B. In two coverage-positive tiles from each of the five maps, stacking R/G/B matches the supplied RGB composite exactly; [alignment evidence](../research/multidata/rgb_alignment.json). uint8 uses /255 and uint16 /65535. Float radiometry requires an explicitly verified scale rather than an inferred divisor. Images and labels retain native resolution; 256-pixel training windows have ignore padding and matching geometric augmentation. Validation/test are overlap-blended at source resolution and counted once per valid image pixel. Different GSD, lighting, crops and sensors remain real domain shifts; preview stretching is never training normalization.

WeedsGalore and CoFly data metadata specify CC BY 4.0. The current ETH dataset record specifies **In Copyright — Non-Commercial Use Permitted**, while its `LICENSE.txt` contains BSD-2-Clause wording about software; the MATLAB utilities themselves use LGPL text. The experiment does not resolve those different scopes by assuming a permissive data license. Combined checkpoints stay in ignored local research storage; neither source imagery nor new weights are redistributed or deployed. Original PestPredict licensing remains undecided. Clear dataset/model commercial and redistribution rights before shipping a combined model.

The complete sources are now local in ignored `data/raw/`; prepared data and raw coordinate-bearing CoFly manifest remain in ignored `data/processed/`. Public numerical manifests contain relative WeedMap/WeedsGalore paths and redacted CoFly IDs plus fingerprints. Dhyan's private collection was neither modified nor used for this training/evaluation.
