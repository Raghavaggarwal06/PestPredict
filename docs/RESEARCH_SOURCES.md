# Research source ledger

Review started December 1, 2026; application QA continued December 2. These are public sources only. “Indexed text” means search-accessible page content was inspected, not an authenticated application. Vendor claims were not independently benchmarked. No video playback or unavailable transcript is represented as watched.

| Source / title | Date where verified | Actually inspected and useful finding |
|---|---|---|
| [PIX4D Magic Tool](https://support.pix4d.com/hc/en-us/articles/7886486253213) | accessed Dec 1 | Official written steps: boundary/grid, optional text description, Select/Ignore examples, cleanup and conversion |
| [Create a targeted spraying map](https://support.pix4d.com/hc/en-us/articles/11186798543261) | accessed Dec 1 | Official layer/annotation/zonation inputs, boundary/obstacle roles and configurable operation grid |
| [Export a targeted spraying map](https://support.pix4d.com/hc/en-us/articles/11317942862109) | accessed Dec 1 | Official export-specific semantics; extensions alone do not imply machine compatibility |
| [Hylio prescriptions in PIX4Dfields](https://support.pix4d.com/hc/hylio-agrosol-gcs-boundary-mission-pix4dfields) | accessed Dec 1 | Official dedicated boundary-mission page, typed obstacle/no-spray zones; differs from general export page's VRA wording |
| [PIX4Dfields release notes](https://support.pix4d.com/hc/en-us/articles/360001122223) | 2.13: June 24, 2026 | Indexed official release text: layer organization and Hylio support; no independent accuracy results |
| [DroneDeploy growing-season workflow](https://www.dronedeploy.com/blog/how-to-use-dronedeploy-during-the-growing-season) | June 24, 2020 | Official article: plant-health maps, scouting and export for downstream prescriptions; historical workflow, not a current feature guarantee |
| [DroneDeploy / Climate FieldView](https://help.dronedeploy.com/hc/en-us/articles/1500004860981-Climate-FieldView) | date not independently checked | Indexed official workflow: boundaries, map export and downstream script creation |
| [Agremo precision-spraying maps](https://www.agremo.com/farming-tools/prescription-map-for-precision-spraying/) | accessed Dec 1 | Indexed official product text: AI Weed Detection feeds spraying tool; vendor compatibility/savings claims are not our evidence |
| [Agremo shapefile export](https://www.agremo.com/documentation/shapefile-export/) | accessed Dec 1 | Indexed official output documentation: vector result layers for downstream use |
| [Solvi prescription files](https://help.solvi.ag/article/113-getting-started-with-prescription-files) | updated Nov 5, 2025 | Official full written guide: index/PlantAI sources, machinery grid review, named export families |
| [Solvi PlantAI-based prescriptions](https://help.solvi.ag/article/115-creating-prescriptions-based-on-plantai-outputs) | accessed Dec 1 | Indexed official text: plant metrics and weed detections as prescription inputs |
| [Solvi pricing](https://solvi.ag/pricing/) | accessed Dec 1 | Indexed current annual plan prices and credit/area conditions; not a quote |
| [Solvi API](https://docs.solvi.ag/) | accessed Dec 1 | Indexed official weed-analysis request semantics; no paid request or upload was made |
| [DJI Terra agricultural prescription guide](https://support.dji.com/help/content?customId=en-us03400005201&documentType=artical&lang=en&paperDocType=paper&re=US&spaceId=34) | accessed Dec 1 | Official written reconstruction/NDVI/recognition-editing and Agras transfer workflow |
| [DJI Terra product](https://enterprise.dji.com/dji-terra) | accessed Dec 1 | Indexed official multispectral/reflectance and agricultural workflow overview |
| [OpenDroneMap multispectral](https://docs.opendronemap.org/multispectral/) | docs version shown 3.6.0 | Official band processing/radiometric normalization guide, supported sensor list |
| [QGIS raster conversion](https://docs.qgis.org/3.44/en/docs/user_manual/processing_algs/gdal/rasterconversion.html) | docs 3.44 | Official polygonize/rearrange/translate documentation; no crop/weed truth implied |
| [McGill agricultural QGIS tutorial](https://adamchukpa.mcgill.ca/qgis/index.html) | date not verified | Indexed university tutorial overview: field GIS and variable-rate liming exercises; reference only, no assets copied |
| [WeedsGalore repository](https://github.com/GFZ/weedsgalore) | WACV 2025 | Official README/loader, data and checkpoint links; 3-/5-band task variants |
| [WeedsGalore paper](https://arxiv.org/abs/2502.13103) | Feb 18, 2025 arXiv v1 | Author publication/metadata and existing locally inspected full text: same-field spatial groups across dates |
| [WeedsGalore data rights](https://doidata.gfz.de/weedsgalore_e_celikkan_2024/README.md) | accessed Dec 1 | Official CC BY 4.0 statement; local archive license retained for public sample attribution |
| [WeedMap](https://projects.asl.ethz.ch/datasets/weedmap-2018/) | dataset 2018 | Official portal: UAV sugar beet, pixel labels, orthomosaics/tiles; exact current archive license not verified |
| [CampanetaWeeds1 API](https://zenodo.org/api/records/15826915) | July 7, 2025 | Fresh JSON metadata/manifest verified; 37.90 GB archive not downloaded |
| [CampanetaWeeds2 API](https://zenodo.org/api/records/17214769) | Sept 27, 2025 | Fresh JSON metadata/manifest verified; 41.88 GB archive not downloaded |
| [CoFly-WeedDB](https://zenodo.org/records/6697343) | June 23, 2022 | Official record: cotton RGB UAV, LabelMe boundaries, CC BY 4.0; archive not downloaded |
| [DRONEWEED publication](https://pmc.ncbi.nlm.nih.gov/articles/PMC11719326/) | article Dec 6, 2024 | Browser challenge on recheck; existing official Europe PMC full text and data README evidence reviewed, no bypass attempted |
| [Europe PMC full text](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11719326/fullTextXML) | same paper | Primary publication fallback: classification crops/boxes, not verified semantic masks |
| [PhenoBench dataset](https://www.phenobench.org/dataset.html) | T-PAMI 2024 citation | Official label/date/size/license page; public page says CC BY-SA 4.0. Archive-level terms not inspected here |
| [PhenoBench devkit](https://github.com/PRBonn/phenobench) | accessed Dec 1 | Official repository identity and developer entry point; no training/checkpoint download |
| [CropAndWeed](https://github.com/cropandweed/cropandweed-dataset) | WACV 2023 | Official README: semantic masks, boxes, soil/moisture attributes and recording-session filename scheme; no archive download |
| [Segmentation Models PyTorch](https://github.com/qubvel-org/segmentation_models.pytorch) | accessed Dec 1 | Official encoder/architecture API and MIT core license; shortlisted future RGB encoder challenger only |
| [Hugging Face SegFormer](https://huggingface.co/docs/transformers/model_doc/segformer) | accessed Dec 1 | Official model documentation and training/inference API reference; no agricultural accuracy inferred |
| [Torchvision DeepLabV3](https://docs.pytorch.org/vision/stable/models/deeplabv3.html) | accessed Dec 1 | Official architecture entry point; distinct from claims about the dataset authors' DeepLabV3+ implementation |

## Video search and access log

| Video | Date available | What was inspected |
|---|---|---|
| [Magic tool · AI weed detection](https://www.youtube.com/watch?v=G2-9fq4TCfk), PIX4D Agriculture | Dec 10, 2025 | Indexed title/description only. Direct page fetch unavailable; official written Magic guide used for technical steps |
| [Spot spraying prescription maps for spraying drones and tractors](https://www.youtube.com/watch?v=NP7pQpORpEc) | not verified | Link/title from official targeted-operation guide; direct video fetch unavailable. Not watched |
| [Spot spraying with PIX4Dfields — outdated](https://www.youtube.com/watch?v=lSuRLjuxYeA), PIX4D | Mar 31, 2021 | Indexed description explicitly redirects to a newer workflow. Not used as current compatibility evidence |
| [Free Drone Mapping Tutorial with WebODM](https://www.youtube.com/watch?v=Jb6P_rcuTSI) | exact date not verified | Indexed description: mission planning, overlap, orthomosaic/export topics; playback unavailable |
| [Orthomosaic projection in DJI Terra](https://www.youtube.com/watch?v=obeeihjXjso) | exact date not verified | Indexed title only; insufficient for implementation details, written DJI documentation used instead |
| [QGIS variable-rate prescription tutorial](https://www.youtube.com/watch?v=n8eaLQBzbVA) | exact date not verified | Indexed French title/description and associated [agricultural portal entry](https://www.agrireseau.net/plantes-fourrageres/videos/108488/tutoriel-pour-generer-un-fichier-de-prescription-pour-l_application-a-taux-variable-avec-qgis?sort=8); no playback/transcript inspected |

Searches for UAV AI weed-segmentation walkthroughs surfaced the WeedsGalore papers rather than an accessible authoritative video. No video-only technical claims were adopted. Search results unrelated to agriculture, generic YouTube help pages and unverified forum compatibility claims were discarded.
