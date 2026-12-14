# Weed dataset master audit

**Study snapshot:** the later [existing-label follow-up](EXISTING_LABEL_IMPROVEMENT.md) adds WE3DS and new spatial/site splits. Its [measured results](EXISTING_LABEL_RESULTS.md) are separate. Carrot-Weed and LCAS carrots are training data in that follow-up; their original holdout results below remain historical evidence.

Audited December 13, 2026 for AgriGuard (formerly PestPredict.AI). This is a source and payload audit, not a claim that every paper's data were downloaded or every license cleared for commercialization.

## Coverage and counting

The [survey repository](https://github.com/AgFood-Sensing-and-Intelligence-Lab/Weed-Datasets-Survey) was pinned at `ad1da4f2231df92b662d8d2bb040ed0c234f5cfa` (the exact full revision is also in the machine-readable evidence; use that value when cloning). It contains the main README, `others/README.md`, and a license. There are no additional spreadsheets, dataset tables, or supplementary inventories in that revision.

We enumerated **53 main-README entries and 14 supplemental entries: 67 references**. Weed25 occurs in both files. Thus there are 66 distinct named references after that explicit duplicate, including collections that overlap other references; this is not a claim of 66 independent datasets or fields. The survey's historical “Coleman 2021 / 10 datasets” link now exposes **41 current collection members**. All 41 are cataloged separately, bringing the survey-linked catalog to **108 reference records** (plus one separately marked rice fallback, **109 CSV rows**), with known mirrors marked. We cannot reconstruct the historical ten reliably. Collection members, repeated dates, species, patches, instances and independent farms must not be counted interchangeably.

The [CSV](../research/datasets/dataset_catalog.csv) records all 25 requested attributes plus evidence, category, audit level and duplication status. Unknown values are explicit. [Pinned entries](../research/datasets/survey_entries.json), [primary URL checks](../research/datasets/source_checks.json), and [count definitions](../research/datasets/catalog_summary.json) make coverage reviewable. A 200 response containing a JavaScript shell is not a verified download or label audit. Weed-AI's listing was readable, but all member metadata requests returned 403 in this session; no access control was bypassed. Some publishers returned 403/timeouts; those are session access results, not proof that data do not exist.

**Verified local payloads:** seven source families, or eight field collections when LCAS carrot and onion are counted separately: WeedsGalore, WeedMap, CoFly, PhenoBench, LCAS CA17/ON17, Carrot-Weed, and excluded non-RGB CWFID. Three families were already cached from the prior study. This is a conservative verified-downloadable lower bound, not an assertion that all other listed sources are unavailable. New acquisitions were approximately 7.63 GB PhenoBench, 586 MB LCAS archives, the small Carrot-Weed/CWFID Git repositories, and a 46.8 MB encoder. The 5.29 GB rice archive was **not** acquired.

## Categories

- **A:** direct pixel supervision with verified class semantics.
- **B:** adaptation, spectral/ontology audit, restricted local research, or representation learning required; not automatically ready for our RGB loader.
- **C:** held-out evaluation/validation role, subject to the stated field/task limits.
- **D:** unsuitable dense crop-versus-weed supervision, such as boxes, classification, counts or occurrence records.
- **E:** unavailable in this audit, unverified data rights, inaccessible metadata or unresolved annotation contract. This does not mean permanently unavailable.

For the 67 survey references: A=2, B=10, C=3, D=29, E=23. A/B are eligibility triage, not a list of downloaded supervised sources. Candidate pixel annotations occur in several B/E sources; the audit does not silently turn those into verified training masks. CWFID's spectral mismatch, Rumex's cropped/manual versus generated masks, and MFWD's laboratory setting make a single “pixel labeled” total misleading. Six actual RGB source families have verified compatible pixel labels for their stated tasks (WG, WeedMap, PhenoBench, LCAS, Carrot-Weed, CoFly); CoFly supports only weed/nonweed. Five support separate crop/weed/background. There are additional advertised but unverified mask sources in the CSV.

## Complete survey triage

Counts below are source-reported unless the audit level in the CSV says payload verified. Crop classes, dates, sensor details, field counts and restrictions are separate CSV columns; unknown field identities remain unknown.

| Reference | Dataset/source | Category | Annotation/task |
|---|---|---|---|
| M001 | Horseradish-Weed | B | YOLO detection; mixed boxes/polygons reported |
| M002 | USU-Corn-WeedDB | D | bounding boxes |
| M003 | Weed Phenological Dataset / TaxonomicalLoss | D | image classification |
| M004 | Weed-crop robotic control dataset | D | YOLO annotations |
| M005 | CWD30 / CWD30-S | D | classification;segmentation extension announced |
| M006 | MH-Weed16 | D | boxes and derived classification crops |
| M007 | WeedStemDetection | E | stem detection;dense labels unknown |
| M008 | WeedsGalore | A | expert dense species masks |
| M009 | Ronay hyperspectral/RGB weeds | B | labeled species;dense semantics require payload audit |
| M010 | Moving Fields Weed Dataset (MFWD) | B | species classification + selected segmentation masks |
| M011 | WeedCube | E | classification |
| M012 | CottonWeedDet3 | D | bounding boxes |
| M013 | PhenoBench | A | dense semantics + plant/leaf instances |
| M014 | Maize-Weed Image Dataset (Olaniyi) | D | LabelImg boxes in JSON/XML/TXT |
| M015 | WE3DS | B | expert dense species masks |
| M016 | RumexWeeds | B | boxes;340 human segmented box crops from 100 images;additional generated masks |
| M017 | CropAndWeed | B | dense labelIds + boxes + stem points |
| M018 | CottonWeedDet12 | D | 9370 bounding boxes |
| M019 | Agricultural plant HSI / HSI-Dataset-API | E | unknown |
| M020 | SorghumWeedDataset_Segmentation | B | VIA pixel polygons;COCO/JSON/CSV |
| M021 | IndianPotatoWeeds | D | classification;dense masks unverified |
| M022 | ImageWeeds / multi-format open-source | D | classification/detection;dense masks unverified |
| M023 | CoFly-WeedDB | C | expert weed species vs nonweed |
| M024 | TobSet | D | crop/weed identification |
| M025 | RoboWeedMap / monocot-dicot weeds | D | object detection |
| M026 | Weed25 | D | image classification |
| M027 | CottonWeedID15 | D | image classification |
| M028 | Eden Library | E | collection;task varies |
| M029 | MMDWWF | D | VOC-style detection annotations |
| M030 | AIWeeds | D | multilabel image classification |
| M031 | LincolnBeet | D | COCO/XML/Darknet boxes |
| M032 | TerraByte lab and field plant images | D | classification/phenotyping;pixel labels unverified |
| M033 | Fawakherji RGBN sunflower/synthesis data | E | crop/weed segmentation claimed |
| M034 | AgBotSamples | D | bounding boxes |
| M035 | PWFID Southern-Pea | E | 100 GIMP dense color masks + vegetation masks |
| M036 | Sudars Food Crops and Weeds | D | object detection |
| M037 | Open Plant Phenotyping Database (OPPD) | D | plant recognition/phenotyping |
| M038 | LCAS Crop versus Weed / CA17 and ON17 | C | pixel-precision masks and separate partial masks |
| M039 | DeepWeeds | D | image classification |
| M040 | WeedMap | B | dense background/crop/weed masks |
| M041 | Weed leaf-counting | D | leaf counts |
| M042 | Sugar Beets2016 | B | dense plant labels on selected frames |
| M043 | Soybean ConvNets SLIC segments | D | 15336 classified SLIC segment crops |
| M044 | Plant Seedlings | D | species classification;generated plant segments |
| M045 | Carrot-Weed | C | corrected vegetation masks + weed/crop IDs |
| M046 | CWFID | B | dense crop/weed + YAML plant polygons |
| M047 | Amsinckia in chickpeas | E | unknown |
| M048 | Brownlow Hill Fireweed | E | unknown |
| M049 | RadishWheatDataset | E | unknown |
| M050 | Emerging ryegrass seedlings in fallow soil | E | unknown |
| M051 | Coleman2021 aggregate collection | E | varies |
| M052 | Wild carrot flowers in canola | E | unknown |
| M053 | PSA2021 OpenCV / BenchBot | D | phenotyping project;weed masks not verified |
| O001 | Xu UAV soybean instances | E | instance segmentation claimed |
| O002 | Yu soybean DeepLabv3+ | E | segmentation claimed |
| O003 | Genze motion-blurred sorghum UAV | E | segmentation claimed |
| O004 | Gao Convolvulus in sugar beet | E | weed detection/segmentation claimed |
| O005 | Weed25 duplicate supplement | D | image classification |
| O006 | Fan cotton seedling Faster-RCNN | E | object detection |
| O007 | Ladybird Brassica | E | phenotyping/annotations scope unknown |
| O008 | Early Crop Weed / Espejo-Garcia | D | image classification |
| O009 | Champ crop/weed plant instances | E | expert instance segmentation claimed |
| O010 | European Russia weed occurrence database | D | biodiversity occurrence records |
| O011 | Vo weed classification explanations | E | image classification |
| O012 | Lottes joint stem/classification | E | stem points + classification |
| O013 | weedNet | E | dense labels claimed |
| O014 | Synthetic SugarBeet Weeds | E | rendered masks |

## Current aggregate members

Every current member was enumerated from the public listing. Metadata/payload access remained unverified after 403 responses. These references are E until their task, rights and fields can be checked; a dataset name is not evidence of exhaustive masks. Known duplicates are shown.

| Reference | Current member | Existing reference/mirror |
|---|---|---|
| W001 | DeepWeeds | M039 |
| W002 | 20200827 - Cobbity Wheat BFLY | possible mirror,not resolved |
| W003 | 20190729 - Annual Ryegrass and Turnipweed in Wheat | possible mirror,not resolved |
| W004 | 20201014 - Cobbity Wheat BFLYS | possible mirror,not resolved |
| W005 | 20210317 - Wild radish in wheat | possible mirror,not resolved |
| W006 | 20201014 - Cobbity Wheat BFLY | possible mirror,not resolved |
| W007 | Precision Sustainable Ag 2021 OpenCV Competition | M053 |
| W008 | Wild carrot flowers in canola | M052 |
| W009 | Vegetable Crops Detection (VCD) - Maize | possible mirror,not resolved |
| W010 | 20200701 - Narrabri Chickpea BFLYS | possible mirror,not resolved |
| W011 | RadishWheatDataset - 30DEG | possible mirror,not resolved |
| W012 | Palmer amaranth | possible mirror,not resolved |
| W013 | Amsinckia in chickpeas | M047 |
| W014 | RadishWheatDataset - 45DEG | possible mirror,not resolved |
| W015 | Brownlow Hill Fireweed | M048 |
| W016 | RoboWeedMap | M025 |
| W017 | LincolnBeet | M031 |
| W018 | Danish Winter Radish Weeds | possible mirror,not resolved |
| W019 | Emerging ryegrass seedlings in a fallow soil | M050 |
| W020 | 20200701 - Narrabri Chickpea BFLY | possible mirror,not resolved |
| W021 | RadishWheatDataset - 60DEG | possible mirror,not resolved |
| W022 | Palmer amaranth - Cornell | possible mirror,not resolved |
| W023 | RadishWheatDataset | M049 |
| W024 | Vegetable Crops Detection (VCD) - Beans | possible mirror,not resolved |
| W025 | Danish thistles | possible mirror,not resolved |
| W026 | ImageWeeds (lentils) | possible mirror,not resolved |
| W027 | ImageWeeds (brassica) | possible mirror,not resolved |
| W028 | ImageWeeds (glycine max) | possible mirror,not resolved |
| W029 | Vegetable Crops Detection (VCD) - Leeks | possible mirror,not resolved |
| W030 | 20190728 - Narrabri Wheat | possible mirror,not resolved |
| W031 | 20190712 - Northern WA Wheatbelt Blue Lupins | possible mirror,not resolved |
| W032 | CornWeed | possible mirror,not resolved |
| W033 | Danish pasture weeds - wild radish creeping thistle | possible mirror,not resolved |
| W034 | Palmer amaranth Growth Stage - 8 (PAGS8) | possible mirror,not resolved |
| W035 | Broadleaf Weeds in Common Couch | possible mirror,not resolved |
| W036 | Multiple weed species detection | possible mirror,not resolved |
| W037 | CottonWeedDet12 | M018 |
| W038 | ImageWeeds (flax) | possible mirror,not resolved |
| W039 | ImageWeeds (field_peas) | possible mirror,not resolved |
| W040 | ImageWeeds (zea mays) | possible mirror,not resolved |
| W041 | ImageWeeds (beta vulgaris) | possible mirror,not resolved |

## Findings that materially changed the experiment

**Corn/soybean:** [USU-Corn-WeedDB](https://zenodo.org/records/20044178) has 800 box-labeled tiles and 8,000 unlabeled tiles from one Utah corn field. The source reports approximately 0.48 cm/pixel and three weed species. These are not pixel masks. AgBotSamples and the Olaniyi maize release also provide detection labels. The soybean ConvNets source provides 15,336 classified SLIC segments from 400 source images; full-frame dense masks were not verified. Xu's UAV soybean instance work remains an unavailable-data reference in the supplement. None establishes a new independent labeled Indiana corn/soybean segmentation benchmark.

**PhenoBench:** [official download](https://www.phenobench.org/dataset.html), 7,630,658,167 bytes; published MD5 `5168bba762053725890478432cdbdb1d` verified. The public labeled train/validation views share one 2020 field; the additional 2021 field is only in hidden-label test data. We selected 100 official training images from each of three dates by seeded filename hashing, extracted 300 genuine RGB images and their semantic masks, and ignored IDs 3/4. The archive contains a duplicated “partial-crop” wording for ID 4; both partial IDs are ignored, so no interpretation of the typo creates supervision. **Rights conflict:** the current page says CC BY-SA 4.0, while the inspected v1.1 archive README says CC BY-NC-SA 4.0. The stricter noncommercial restriction applies here; no trained weights are published or commercially promoted.

**CWFID:** acquired to inspect its contract, then excluded. All 60 stored images repeat channel one in channel three, matching the published red/NIR/red acquisition description. A three-channel PNG is not automatically RGB. Source annotations include typed YAML polygons; conflicting color descriptions in secondary literature must not be generalized to other releases. No false RGB was fabricated.

**LCAS:** [official source](https://lcas.lincoln.ac.uk/wp/research/data-sets-software/crop-vs-weed-discrimination-dataset/) provides 20 carrot and 20 onion images from separate North/South Scarle fields, registered genuine RGB and NIR, pixel-corrected masks, and separate partial masks. Only RGB and full truth are used. Full masks encode crop red, weed blue and nonvegetation black; 93 dual-colored carrot pixels are ignored. Partial masks are excluded. Color codes refer to annotation images, never green vegetation in the input. Parallax and approximate 0.4 mm/pixel resolution differ from UAV imagery. CC BY-NC-SA 3.0 limits this to local noncommercial research.

**Carrot-Weed:** [official repository](https://github.com/lameski/rgbweeddetection), 39 phone RGB images of 3264×2448, near Negotino, North Macedonia. The [authors' paper](https://repository.ukim.mk/bitstream/20.500.12188/20773/1/ICT2017_Lameski_Zdravevski_Trajkovik_Kulakov.pdf) explicitly defines 0=ground, 1=weed, 2=carrot; our adapter swaps 1/2 into the project convention. Initial vegetation segmentation was manually inspected/corrected; these are reference annotations, not perfectly adjudicated botanical truth. Author terms permit noncommercial use. The entire collection is one conservative fresh test component, not 39 independent farms.

**Other valuable sources:** WE3DS has expert species masks and genuine stereo RGB, but is a 10.78 GB proximal RGB-D source needing field/ontology verification. CropAndWeed provides real `labelIds`, boxes, stems and session metadata under noncommercial terms; ambiguous fallback vegetation must be ignored. MFWD describes plants grown in a phenotyping facility, despite mentioning maize/sorghum in its title. It is not a UAV field dataset. Rumex supplies 340 human-segmented box crops from 100 images, plus many automatically generated masks; generated masks must not be reported as expert test truth. PWFID pea provides 100 color masks but no confirmed data license in its README. SorghumWeedDataset has 252 high-resolution images with expert polygons; exhaustive negative/background scope and field identities need payload inspection before rasterization. None was blindly mixed into this UAV run.

**Rice fallback attempt:** [WeedyRice-RGBMS-DB](https://data.mendeley.com/datasets/vt4s83pxx6/1), outside the survey, reports 734 aligned RGB/multispectral images and expert-corrected SAM binary masks under CC BY 4.0. We checked the official file size/checksum and normal file/archive routes. File links returned a Cloudflare challenge; the normal Download All redirect returned S3 403. No imagery was acquired, no labels or metrics are inferred, and no crop IoU is possible from its binary masks even if obtained later. It is recorded separately from the 67 survey references.

## Rights and reproduction

No raw dataset, private collaborator image, coordinate-bearing metadata, new encoder or trained checkpoint is committed. Original code/weight licensing remains undecided. Noncommercial dataset terms and PhenoBench's conflicting notices prevent treating experimental weights as commercially cleared. Public research plots contain numerical results only; image comparisons remain local.

```bash
python scripts/audit_weed_survey.py --fetch
python scripts/build_dataset_catalog.py
python scripts/acquire_expansion.py phenobench
python scripts/acquire_expansion.py lcas_carrots
python scripts/acquire_expansion.py lcas_onions
python scripts/acquire_expansion.py resnet18
```

The audit commands cache metadata under ignored `data/raw/`. The catalog builder uses the saved reviewed triage and current collection listing; a live source change requires review, not automatic adoption. See [selection](DATASET_SELECTION_STRATEGY.md), [training](MULTI_SOURCE_TRAINING.md), [evaluation](GENERALIZATION_EVALUATION.md), and [deployment decision](MODEL_DEPLOYMENT_DECISION.md).
