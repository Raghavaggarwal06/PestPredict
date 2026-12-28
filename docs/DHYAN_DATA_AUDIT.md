# Private collaborator data audit — public-safe summary

The full local read-only audit is preserved under the ignored `.private/audit_archive/` directory. This publishable summary deliberately omits source paths, filenames, field identifiers, acquisition metadata, coordinates and private derived results.

The supplied DJI M3M collection contains RGB and narrow-band imagery, georeferenced processed products and processing metadata. No verified weed/crop/soil ground-truth annotations were established. Generic vendor semantic artifacts, vegetation indices and positioning reports are not weed reference labels. Usage, public-display, redistribution and commercialization permissions remain unconfirmed.

Decision: **private local inference/demo only, conditionally; no training or accuracy benchmark**. RGB can enter the current model with reviewed validity/scaling. The processed spectral bands require explicit grid/radiometry checks and a compatible trained model. Geographic exports must preserve actual raster metadata and remain private.

Provider clarification, relayed by the project owner: the crop is **corn/maize**. This is a crop-identity report, not reviewed crop/weed segmentation ground truth. Planting rows can guide expert interpretation; vegetation within or outside a row still needs review, and background/residue must not be labeled weed by assumption. No usage/display permission was supplied by that clarification.

The alpha-versus-zero-nodata issue was corrected and tested. A later authorized local workflow selected 25 bounded regions independently of predictions and created a separate blinded annotation kit. No original imagery was modified or full orthomosaic loaded into RAM. Public navigation excludes this collection by default. See [private-demo access policy](DHYAN_DEMO.md), [data card](DATA_CARD.md) and [limitations](LIMITATIONS.md).

Next: obtain permission, arrange expert-reviewed pixel labels, and reserve independent fields before any adaptation. Crop identity is provider-reported maize; accuracy remains unmeasured. No private source or derived imagery is committed to make the public demo look complete.
