# Model deployment decision — December 13, 2026

**Keep the original bundled model and current application default unchanged. No new model is deployed or offered as a production option.**

The preregistered gate requires at least three fresh independent aerial test fields, minimum field weed F1≥70%, recall≥80%, crop→weed FP ≤5%, clear data/model rights, and resource/end-to-end checks. This study has one fresh ground-camera test component and a previously inspected aerial diagnostic. Therefore it cannot pass the operational aerial-validation requirement, regardless of an attractive within-field or ground-camera score.

Additional restrictions: PhenoBench archive/current-site license notices conflict (NC-SA versusSA); WeedMap's commercial data/model scope remains unresolved; LCAS/Carrot-Weed restrict commercial use; encoder pretraining rights require review; the project's original code/weight license is still undecided. New checkpoints remain ignored local research artifacts. The larger ResNet18 U-Net is approximately 50 MB float32 and its measured Mac memory is not a Render 512 MB guarantee.

[Measured results, all failures and crop harm](MODEL_BENCHMARKS.md) · [Generalization interpretation](GENERALIZATION_EVALUATION.md) · [Frozen protocol](../research/expansion/protocol.json) · [Validation selection and hashes](../research/expansion/locked_models.json).

The application loader, default bundled checkpoint, local model menu, candidate-zone processing, saved private demo and Render configuration are unchanged. Public baseline inference/GIS and hosted UI smoke tests pass. The research loader handles the new architecture and explicit normalization/checkpoint fingerprints separately; it is not wired into production merely because it loads correctly. No new model's GIS export or public resource compatibility is represented as an operational validation. Historical benchmark metrics are immutable.

Before promotion: obtain compatible commercial/data/model permissions, several genuinely untouched aerial corn/soybean field tests, acceptable worst-field recall/crop harm, probability/calibration assessment, a fingerprinted end-to-end georeferenced probability/mask/GeoJSON test, and Linux/target-device memory/latency validation. Any public deployment is a separate explicit action. All outputs remain decision-support research predictions; operator review is required before spraying, and no executable spray prescription is produced here.


The [existing-label follow-up](EXISTING_LABEL_RESULTS.md) separately measures a within-field corn ensemble gain and broader transfer experiments using published expert masks. It does not satisfy this operational promotion gate: the reserved new acquisition site is ground-camera imagery on the same experimental farm, and no Indiana field reference labels or compatible commercial rights were established. New local private previews are research comparisons only.
