# Architecture

```mermaid
flowchart LR
  A[Public sample or local upload] --> B[Header / band / disk preflight]
  B --> C[RasterInput: validity and explicit normalization]
  C --> D[Frozen RGB U-Net / MPS or CPU]
  D --> E[Overlap blending / probability and mask]
  E --> F[Local review and threshold adjustment]
  F --> G[Metric area / buffer / merge / clip / exclusions]
  G --> H[Candidate WGS84 GeoJSON]
  I[Independent expert labels] -. future evaluation .-> F
```

Streamlit calls reusable package services; it does not contain training logic. `projects.py` validates interactive jobs and calls `inference.py`. `RasterInput` centralizes alpha/nodata, finite-value masks, band selection and dtype scaling. Large-raster CLI inference uses windowed reads and disk-backed accumulation. `geospatial.py` polygonizes, projects to local metric equal-area coordinates, applies explicit review rules and exports WGS84.

`map_view.py` renders a bounded preview in a self-contained HTML canvas with zoom/pan, keyboard access, layer toggles and zone inspection. It uses no basemap/CDN or external service. Display simplification/feature limits do not alter full-resolution exports. GIS polygonization currently reads a whole one-band mask; the UI pixel limit bounds this cost. It is not an out-of-core vectorizer.

`regions.py` selects private windows without a model; `dhyan_demo.py` freezes selection before inference and creates a separate blinded annotation kit. `dhyan_ui.py` reads saved private outputs only. The private navigation entry requires an explicit local environment flag and is absent by default. No private source paths are rendered by the public UI.

Public sample manifests are a curated allowlist. Raw data, general outputs, uploads, private files and large checkpoints are ignored. The only checkpoint distribution exception is the audited small baseline under `samples/model/`. No cloud storage, aircraft control or vendor mission conversion is part of this architecture.
