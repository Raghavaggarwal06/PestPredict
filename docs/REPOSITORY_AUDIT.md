# Repository and environment audit

Audited December 1, 2026, before implementation.

The repository contained only `.git/`. `main` had no commits. There were no Python files, dependencies, datasets, imagery, masks, models, checkpoints, notebooks, geospatial files, or existing assets to reuse or preserve. No applicable AGENTS.md was present in the project or its ancestor directories.

The default Homebrew Python was 3.14.3 with a small general-purpose package set and no PyTorch, NumPy, Rasterio, or GIS stack. An existing native arm64 Python 3.13 installation was available at `/usr/local/bin/python3.13`; it was used to create the project-local `.venv`. No system Python packages were changed. Initial available disk space was about 392 GiB.

Network access from sandboxed shell commands initially failed DNS resolution. Public-source downloads and dependency installation succeeded with the tool's network approval. MPS reported unavailable inside the sandbox and available outside it; actual training, held-out evaluation, and field inference used MPS outside the sandbox. Normal terminal usage on the Mac can use `--device auto`; CPU remains supported.

Implemented structure:

```text
src/pestpredict/     aligned reads, preparation, U-Net, training, metrics,
                    evaluation, tiled inference, GIS, threshold adjustment
scripts/            public downloads, prepare, QA, train, evaluate, predict, export
app/                local Streamlit interface
configs/            baseline training configuration
tests/              preprocessing, ML, metrics, raster/GIS, demo tests
docs/               audit, evidence, evaluation, limitations
data/raw/           ignored downloaded imagery and annotations
data/processed/     ignored aligned patches and reproducible split manifest
results/            actual run histories, metrics, images, local artifacts
```

The small labeled archive and one approved full-field file were downloaded from GFZ. No pretrained weights, enormous combined dataset, or NVIDIA software were downloaded. The full-field member was fetched using a bounded HTTP byte range and verified with its ZIP CRC and uncompressed size, avoiding the rest of the 11 GB archive.
