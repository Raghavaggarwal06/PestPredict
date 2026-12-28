# Data storage and attribution

Downloaded imagery and generated patches live here and are ignored by Git. Do not commit private farm imagery, field boundaries, credentials, or location metadata.

Primary source: **WeedsGalore**, Celikkan et al., WACV 2025, GFZ and collaborators. [Paper](https://arxiv.org/abs/2502.13103), [official data](https://doidata.gfz.de/weedsgalore_e_celikkan_2024/), [code](https://github.com/GFZ/weedsgalore). Dataset CC BY 4.0; original copyright/license included in the archive. Cite and credit the authors when sharing derived examples or models. We do not claim to have collected these data.

Labeled ZIP SHA256 observed and verified in this implementation:

```text
5d8395c274d990cd8fbfa728445f65c398be2b5d777bd5145eb9ae5ca4d9b68c
```

This hash records the retrieved artifact's identity; it is not a publisher-signed authenticity claim.

```text
raw/weedsgalore-dataset/     156 original five-band scenes and labels
raw/2023-06-06_om.tif        optional approved, real WGS84 field image
processed/rgb256/           1,404 patches; manifest.json records source splits
fields/                     reserved for private operator imagery; ignored
```

RGB order is `[R,G,B]`; optional five-band order is `[R,G,B,NIR,RE]`. uint8 values are divided by 255 and uint16 values by 65535, preserving full bit depth. No per-scene percentile stretch enters the network. Floating-point rasters require an explicit divisor. A different sensor/processing chain can change radiometry even after the same numerical scaling; it requires validation.

Labels retain background=0 and crop=1; original 2–5 weed species become weed=2. Ignore=255 marks nodata/padding. Each original split is assigned before patches are created; no tile is reassigned randomly. The authors' spatial groups, including repeat observations, remain intact.

The field image has white exterior fill and no nodata tag. The provided field command explicitly excludes pixels with **all selected bands equal to 255**, based on direct inspection; that is a source-specific choice, not a default assumption for all imagery. No crop boundary or no-treatment zones have been supplied, so “eligible area” in the demonstration is the valid imagery footprint, which includes headlands.
