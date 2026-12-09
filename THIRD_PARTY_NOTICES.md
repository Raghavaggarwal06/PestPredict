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
