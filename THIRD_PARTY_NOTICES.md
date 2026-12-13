# Third-party notices

## WeedsGalore data

**Ekin Celikkan, Timo Kunzmann, Yertay Yeskaliyev, Sibylle Itzerott, Nadja Klein, Martin Herold**, *WeedsGalore: A Multispectral and Multitemporal UAV-Based Dataset for Crop and Weed Segmentation in Agricultural Maize Fields*, WACV 2025, pp. 4767–4777.

- [Official repository](https://github.com/GFZ/weedsgalore)
- [Official data/rights README](https://doidata.gfz.de/weedsgalore_e_celikkan_2024/README.md)
- [Paper](https://arxiv.org/abs/2502.13103)
- **Data license: CC BY 4.0**, full text at [samples/LICENSE-CC-BY-4.0.txt](samples/LICENSE-CC-BY-4.0.txt).

Three original 600×600 test scenes are adapted into RGB GeoTIFFs with their original 16-bit values and no geographic reference. Display PNGs use a percentile stretch. Original semantic species labels 2–5 are combined into weed=2; background=0 and crop=1 are retained. Model overlays/visualizations are derived from these attributed samples. Changes are made by PestPredict; the dataset authors do not endorse the resulting application or its predictions. Public UI screenshots show only these CC BY samples and our clearly synthetic fixture.

The original GFZ **code** is Apache-2.0, a separate license from its data. It was inspected as documentation of labels; this application does not vendor its implementation. The saved baseline weights were trained by this project using the attributed data; their own licensing remains undecided, rather than automatically inheriting the upstream code license.

## Other components

PyTorch, Rasterio/GDAL, Shapely, PyProj/PROJ, NumPy, Pillow, Matplotlib, PyYAML, Certifi and Streamlit are dependencies, not copied vendor assets. Their installed distributions carry their own license terms. Ruff and Playwright are development tools. No competitor logo, screenshot, interface asset or source code is bundled.

## Additional datasets used in local research

The December 9 multi-dataset study uses the [WeedMap dataset by Sa et al.](https://doi.org/10.3929/ethz-c-000788571), associated with *WeedMap: A Large-Scale Semantic Weed Mapping Framework Using Aerial Multispectral Imaging and Deep Neural Network for Precision Farming*, Remote Sensing 2018, DOI 10.3390/rs10091423. The current ETH record permits noncommercial use; its included BSD-2-Clause text refers to software, and separate MATLAB utilities carry LGPL notices. The scope is unresolved for commercial data/model use. Raw images and combined-model weights are not redistributed here; only numerical audit/evaluation evidence is included.

[CoFly-WeedDB by Krestenitis et al.](https://zenodo.org/records/6697343), DOI 10.5281/zenodo.6697343, is distributed with CC BY 4.0 metadata. The expert masks identify Johnson grass, purslane and field bindweed against nonweed background. The entire labeled source is an external binary evaluation holdout; no separate cotton/soil labels are invented. No CoFly raw imagery is bundled in Git. Any local comparison figures are project-generated derivatives and do not imply author endorsement.

Optional OpenCV is used only for the reproducible image-overlap audit; its upstream distribution carries its own license. No ETH MATLAB implementation is vendored. [Dataset decisions and verified mappings](docs/DATASET_INTEGRATION.md).

## December 13 AgriGuard research expansion

[PhenoBench, Weyler et al.](https://www.phenobench.org/dataset.html), *PhenoBench — A Large Dataset and Benchmarks for Semantic Image Interpretation in the Agricultural Domain*, IEEE T-PAMI46(12),9583–9594,2024. The verified v1.1 archive README states **CC BY-NC-SA4.0**; the current website states **CC BY-SA4.0**. The study retains both notices and applies the stricter noncommercial restriction pending clarification. Only selected official training RGB/semantic pairs are extracted locally; neither raw images nor new weights are redistributed.

[LCAS Crop versus Weed data, Bosilj, Aptoula, Duckett and Cielniak](https://lcas.lincoln.ac.uk/wp/research/data-sets-software/crop-vs-weed-discrimination-dataset/), *Transfer learning between crop types for semantic segmentation of crops versus weeds in precision agriculture*, Journal of Field Robotics37(1),7–19,2020. CA17 and ON17 are distributed under **CC BY-NC-SA3.0**. Their full pixel-corrected reference masks are used only for local independent-field validation. Partial masks, raw imagery and coordinates are not bundled.

[Carrot-Weed, Lameski, Zdravevski, Trajkovik and Kulakov](https://github.com/lameski/rgbweeddetection), *Weed detection dataset with RGB images taken under variable light conditions*, ICT Innovations2017,112–119. The author README permits noncommercial use and requests citation. The entire39-image collection is a local ground-camera test; no raw or derived image comparison is published here.

[CWFID, Haug and Ostermann](https://github.com/cwfid/dataset), *A Crop/Weed Field Image Dataset for the Evaluation of Computer Vision Based Precision Agriculture Tasks*, ECCV Workshops2014/2015, DOI10.1007/978-3-319-16220-1_8. Author terms permit noncommercial research only. It was acquired for spectral/annotation inspection and excluded from RGB training/testing because the stored red/NIR/red inputs are not genuine RGB.

The ImageNet ResNet-18 encoder is from [PyTorch's official checkpoint](https://download.pytorch.org/models/resnet18-f37072fd.pth), full SHA256 `f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec`. Its documented mean/std come from the [official model reference](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet18.html). Torchvision source uses [BSD-3-Clause](https://github.com/pytorch/vision/blob/main/LICENSE); a software license alone is not a clearance of every pretraining-image or downstream commercial right. The encoder is loaded locally into a small project implementation of the standard ResNet18 equations; no torchvision dependency, pretrained checkpoint or third-party source file is vendored. New model weights remain local research artifacts.

The [Weed-Datasets-Survey](https://github.com/AgFood-Sensing-and-Intelligence-Lab/Weed-Datasets-Survey) repository is Apache-2.0; that does **not** license the independent datasets it links. The catalog records citations, source attributes and our review decisions, with unavailable/unknown metadata explicit. [Complete audit and evidence](docs/WEED_DATASET_MASTER_AUDIT.md).
