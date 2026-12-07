# Private saved-region demo — publication-safe status

The private local workflow remains functional. It uses 25 prediction-independently sampled 512×512 regions, the frozen original RGB U-Net, threshold 0.5, exact window transforms and geographic verification. A separate annotation kit contains originals, validity masks and genuinely blank templates, with no model predictions. It has not been sent to anyone automatically.

All imagery, source references, field coordinates, detailed manifests, geographic outputs, private result summaries and full audit history remain beneath the ignored `.private/` directory. No such material is bundled in the public sample registry or public screenshots. The source files remain unchanged. No retraining or private-data accuracy result is established.

For **authorized local review only**, start the app with `PESTPREDICT_PRIVATE_REVIEW=1`. This reveals the saved-only Dhyan Field Demo page. It reads small saved regions; it does not reopen the orthomosaic or run inference while browsing. The normal app hides this page. Never enable private review on a public host; this environment flag is an access opt-in, not evidence of public-display consent.

The provider has identified the crop as corn/maize, as relayed by the project owner. Expert crop/weed pixel annotations and explicit usage/competition-display permission are still required. Row pattern can assist annotation but is not ground truth. Do not publish screenshots, upload the annotation kit, treat blank masks as labels, or claim Indiana performance. Full local instructions and observed timings remain in `.private/audit_archive/`. The public competition uses attributed WeedsGalore scenes and clearly synthetic GIS fixtures instead.
