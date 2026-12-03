# Verified source audit

Checked December 1, 2026. “Not verified” means the inspected material did not establish that property; it does not mean the property is absent. Geographic field coordinates in a paper do **not** establish a usable affine transform for its downloadable image crops.

## 1. GFZ/weedsgalore — selected primary source

**Title/type:** WeedsGalore Dataset; official code repository and links to the WACV 2025 research dataset. Code: Apache-2.0; data: CC BY 4.0 with attribution, including commercial reuse. [Repository](https://github.com/GFZ/weedsgalore), [data license README](https://doidata.gfz.de/weedsgalore_e_celikkan_2024/README.md).

**Agronomy/imaging:** maize; amaranth, barnyard grass, quickweed, other weeds; Marquardt, Potsdam, Germany. Four 2023 capture dates. DJI P4 Multispectral: R/G/B/red-edge/NIR, respectively 650/560/450/730/840 nm centers. Aligned 600×600 scene crops at 2.5 mm GSD; dense semantic and instance annotations. The authors' spatial partitions keep repeat locations in one split. This is one field, not independent-field validation. [Original paper, sections 3.1–3.3](https://arxiv.org/html/2502.13103v1).

**Downloaded/inspected:** 156 scenes; 104 train, 26 validation, 26 test. Single-band PNGs are uint16. Semantic values: 0 background, 1 crop, 2–5 weed species, verified against the [official loader](https://github.com/GFZ/weedsgalore/blob/main/src/datasets/weedsgalore/weedsgalore.py). Empty `logs/` directories do not supply transforms. Scene PNGs have no embedded CRS/affine. The adapter preserves crop/background and merges species to weed.

**Accessibility:** labeled archive 321 MiB, downloaded and SHA256 checked; images and annotations available without login. Four optional GeoTIFF orthomosaics are in a separate roughly 11 GB ZIP. [Official download manifest](https://doidata.gfz.de/weedsgalore_e_celikkan_2024/). One approved member, `2023-06-06_om.tif`, was range-downloaded (1,312,620,675 compressed bytes; 1,373,217,758 extracted bytes). It is RGB uint8, 21,912×23,757, EPSG:4326, with a real affine. Its white fill has no nodata tag; our run explicitly excludes all-band 255 pixels. Raw orthomosaic metadata/provenance is preserved locally. It has no supplied ground-truth mask.

**Suitability:** best balance of relevant maize UAV data, reliable pixel masks, reusable spatial split, moderate download, and a separate real geographic input. RGB first; five-band preparation/model support exists but no five-band accuracy result is claimed.

## 2. WeedMap: Large-scale Multispectral Weed Mapping Dataset

**Type:** dataset portal, with a related 2018 publication. Sugar beet fields in Eschikon, Switzerland, and Rheinbach, Germany. Weed is a combined class; species identities are not established by the portal. RGB and multispectral: RedEdge-M has B/G/R/red-edge/NIR; Sequoia has G/R/red-edge/NIR. Composites include CIR and NDVI. Pixel ground truth separates background/crop/weed; reflectance TIFFs and masks accompany orthomosaics and tiles. [Official portal](https://projects.asl.ethz.ch/datasets/weedmap-2018/).

The paper reports orthomosaic dimensions from 4,319×4,506 to 7,221×5,909; GSD 0.83–1.18 cm; processing tiles 480×360. Geographic orthomosaics are described, but exact CRS and affine in the currently downloadable files were not inspected. [Original paper, tables 1–3](https://www.mdpi.com/2072-4292/10/9/1423).

**Download/license:** portal advertises a 5.36 GB total and smaller bundles through an ETH DOI. The DOI redirected to an ETH Research Collection endpoint unavailable to the browser tool. No archive downloaded. Dataset-specific license/commercial terms remain **unverified**; the paper's CC BY license alone does not prove the dataset license. [Current download DOI](https://doi.org/10.3929/ethz-c-000788571).

**Suitability:** strong segmentation alternative, less crop-relevant and less immediately accessible than WeedsGalore. Do not combine incompatible camera channels blindly.

## 3. Zenodo 15826915 — CampanetaWeeds1

**Actual title/type:** **CampanetaWeeds1**, Dataset, open access, published July 7, 2025. The record's manifest contains one file: `weeds1.tar.gz`, **37,897,023,058 bytes**, MD5 `29f0780bddd194765dfe6ea0dde74ac2`. Metadata license is CC BY 4.0; attribution required, no noncommercial restriction in that license. Verified directly via [record API](https://zenodo.org/api/records/15826915); retained evidence: [JSON](sources/zenodo-15826915.json). [Record](https://zenodo.org/records/15826915).

Agronomy, modality, labels, resolution, georeferencing, and shared limitations are described below. The archive was not downloaded; per-flight membership and raster headers within this particular archive remain unverified.

## 4. Zenodo 17214769 — CampanetaWeeds2

**Actual title/type:** **CampanetaWeeds2**, Dataset, open access, published September 27, 2025. One manifest file: `weeds2.rar`, **41,876,565,686 bytes**, MD5 `355a351e6c6d1796f466bdcd8bc3a1f7`. CC BY 4.0 metadata license, permitting commercial reuse with attribution. Verified directly via [record API](https://zenodo.org/api/records/17214769); retained evidence: [JSON](sources/zenodo-17214769.json). [Record](https://zenodo.org/records/17214769).

Its name and archive contents were not guessed from the identifier. No large archive downloaded. Exact per-record flight membership and image dimensions remain unverified.

### Shared Campaneta properties, verified in the authors' publication

Commercial citrus/orange orchard, Corbera, Valencia, Spain; flights October 2023, December 2023, April 2025. DJI Mavic 3 Multispectral; RGB plus narrow R/G/red-edge/NIR; reported GSD 0.65 cm/pixel. JPEG/TIFF and YOLO rectangle annotations, **not verified pixel segmentation masks**. RGB JPEGs are nongeoreferenced; authors describe georeferenced multispectral layers and transferring boxes using reference bounds. Actual archive CRS/affine not inspected.

The abstract says six weed species plus disturbance, but the detailed class list enumerates **five named weeds** (Araujia sericifera, Cortaderia selloana, Rubus ulmifolius, Galium aparine, Conyza canadensis) plus boar digging. This inconsistency requires checking annotation class files before training. No crop/soil pixel labels established. [Authors' data paper, sections 3–4](https://pmc.ncbi.nlm.nih.gov/articles/PMC12681797/), [accessible full-text XML](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12681797/fullTextXML).

**Suitability for both:** object detection and multispectral research, poor primary choice for pixel segmentation; their boxes must not be treated as exact weed silhouettes. Data manifests say CC BY; the associated article itself is CC BY-NC, a separate work/license.

## 5. Zenodo 6697343 — CoFly-WeedDB: A UAV image dataset for weed detection and species identification

**Type:** open dataset. Cotton, Larissa, Greece; Johnson grass, field bindweed, purslane. 201 RGB UAV images from DJI Phantom Pro 4 at 5 m altitude; no NIR/red-edge. Expert LabelMe boundaries support rasterization into weed species masks; the record does not establish distinct cotton/soil labels. [Official record](https://zenodo.org/records/6697343), [API manifest](https://zenodo.org/api/records/6697343), [retained evidence](sources/zenodo-6697343.json).

**Resolution/georeferencing:** exact pixel dimensions, GSD, and per-image CRS/affine are not specified by the inspected record. The acquisition location is insufficient for GIS export. Archive headers were not inspected.

**Download/license:** images and annotations advertised together in `CoFly-WeedDB.zip`, approximately 1.2 GB in the manifest (larger than the description's approximately 436 MB of RGB imagery). CC BY 4.0; commercial reuse allowed with attribution. Not downloaded.

**Suitability:** useful RGB weed-segmentation alternative, but cotton domain and weaker scene grouping/GIS evidence than the selected dataset. Do not assume adjacent coverage-mission frames are independent.

## 6. PMC11719326 — Drone imagery dataset for early-season weed classification in maize and tomato crops

**Type:** Data in Brief publication describing **DRONEWEED**, not itself a mask archive. Spain: maize at La Poveda/Arganda del Rey, tomato at Santa Amalia. RGB Sony ILCE-6300L on UAV; 6,000×3,376 raw images, 0.17 cm GSD. Final 67,558 specimen JPEG crops vary in dimensions. Maize weeds: Atriplex, Chenopodium, Convolvulus, Datura, Lolium, Salsola, Sorghum; tomato weeds: Cyperus, Portulaca, Solanum. [Article](https://pmc.ncbi.nlm.nih.gov/articles/PMC11719326/), [accessible XML](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11719326/fullTextXML).

The workflow uses PASCAL VOC boxes to produce species-labeled crops; pixel masks are not established. Orthomosaics were used upstream, but those final JPEGs do not establish geographic alignment. No multispectral bands. Article is CC BY 4.0. [Data repository](https://doi.org/10.20350/digitalCSIC/16559) was inspected and exposes Maize_1/2 and Tomato_1/2 ZIP links; no imagery downloaded. Its [README](https://digital.csic.es/bitstream/10261/368094/7/README.txt) was also inspected and records usage license/restrictions as **N/A**, so explicit dataset commercial-use terms remain unresolved. The inspected README is retained locally and is not redistributed here.

**Suitability:** classification/species recognition research, not a substitute for exact weed segmentation labels.

## Decision and access caveats

Use **WeedsGalore only** for this MVP. Keep its official spatial groups and evaluate complete source scenes once each. Date-only splitting would mix repeat locations and was rejected. No independent Indiana or independent-field result is established. All source reviews used official material. Browser errors on Zenodo were resolved through the API; PMC browser challenges were resolved through Europe PMC full text. WeedMap's archive/license access remains unresolved. None of the uninspected archives is represented as downloaded or validated.
