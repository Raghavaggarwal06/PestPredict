# Roadmap and release boundary

## Delivered competition preparation

Local Streamlit workspace; actual frozen-model inference; offline interactive layer review; probability/overlay/mask export; area/buffer/explicit merge/clipping/exclusions; WGS84 candidate GeoJSON; published complete-test evidence; attributed small public samples and checkpoint; synthetic GIS exercise; private opt-in saved-region review; CPU tests, smoke test and CI configuration; public-only browser screenshots.

A [free teammate website](https://pestpredict-team-demo.onrender.com/) is now deployed for small public/authorized images. This is current-image classification, not future weed forecasting. Hosting limits and actual live checks are in [DEPLOYMENT.md](DEPLOYMENT.md).

## Completed December 9 model study

B/C/C2 training and full evaluation are complete; [results](MODEL_COMPARISON.md). The original-field weed F1 improved to 85.35% B / 85.39% C2, but all independent cotton-field F1 scores remain below 2%. Adding WeedMap did not demonstrate useful transfer. All candidates failed promotion; the original local/hosted default remains unchanged. The current research suite has 121 tests and passing Linux CI. Do not repeat the completed training study as though it were merely planned.

## Next evidence gate

The provider has reported maize/corn. Obtain usage/display permission and blinded agronomist labels with independent review; row geometry alone is not ground truth. Collect separate Indiana fields/dates and lock field-level splits before adapting models. Validate radiometry/GSD and surveyed geographic accuracy. The next experiment should evaluate the frozen models on permissioned, blinded expert labels for the 25 private corn regions, with that field excluded from adaptation. Subsequent tuning needs other training/validation fields and a new reserved test; do not tune on the now-inspected CoFly test. Test soybean fields separately before making soybean claims.

## Next usability work

Manual GIS geometry review/editing with an audit trail; larger-raster blockwise connected components/vectorization; explicit job cancellation/resume; probability calibration; per-field evaluation uncertainty; user testing with agronomists/operators and measured time-to-review.

## Commercialization prerequisites

Rights-holder code/weight license decision; consent and data governance; validated detection domain and failure policy; operator-approved treatment constraints; verified equipment schemas/import tests and supervised trials. Willingness to pay, savings and return on investment remain hypotheses. The shared cloud demo is limited to small images; large-field cloud infrastructure, autonomous control and aircraft prescriptions remain outside the release.
