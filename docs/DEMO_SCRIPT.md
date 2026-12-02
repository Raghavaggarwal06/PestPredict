# December 6 demonstration — 3 to 5 minutes

**0:00–0:30 · Problem and hypothesis.** “Scouting and localized treatment planning take operator time. We are testing whether a trained segmentation model can identify candidate weed regions without asking the user to select positive and negative examples on each field.” Do not claim measured herbicide savings.

**0:30–1:30 · Actual inference.** Open the public mixed-vegetation WeedsGalore scene. State its CC BY source, then click Run automatic analysis. Show real progress, original image, model overlay and probability. “These are predictions requiring review.” No manual training clicks are used.

**1:30–2:30 · Evidence and failure.** Open Model Evaluation: precision 76.33%, recall 87.58%, F1 81.57%, IoU 68.87%. “All 26 held-out scenes were scored; they are spatial groups within one German maize field, not independent farms.” Show the difficult early scene and error colors. “Indiana accuracy is not established.”

**2:30–3:45 · GIS mechanics.** Open the synthetic GIS sandbox. “This is invented geometry, not a field validation. The model's empty prediction is shown honestly.” Choose the synthetic reference mask in Treatment Zones to demonstrate filtering, buffering/merging and polygon review. Download WGS84 GeoJSON. “These are standard candidate GIS areas; we have not validated DJI or Hylio import or generated a spraying mission.”

**3:45–4:30 · Path forward.** “Next we need permission, agronomist-reviewed labels, independent Indiana field tests, crop/weed failure analysis and verified equipment integration. Private collaborator data remain local and are not shown.” Explain the local, inspectable/reproducible workflow as a product hypothesis, not proof of novelty or revenue.

**Optional final 30 seconds.** Show how a threshold adjustment changes model-positive coverage while candidate coverage is reported separately. The review setting does not alter the published test benchmark. Invite questions using [JUDGE_QA.md](JUDGE_QA.md).
