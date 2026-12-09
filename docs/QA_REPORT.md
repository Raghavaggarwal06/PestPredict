# Executed release checks

## Current study verification — December 9, 2026

The multi-dataset implementation/results revision `3ffb617` passed **121 local tests**, Ruff lint/format, compilation, CPU inference/GIS checks for B/C/C2, hosted AppTest and isolated C2 Streamlit inference/version/threshold checks. Both final Linux runs passed: [push](https://github.com/Raghavaggarwal06/PestPredict/actions/runs/48393390414), [PR](https://github.com/Raghavaggarwal06/PestPredict/actions/runs/48393549104). [Machine-readable QA](../research/multidata/qa.json) records the executed checks and local-memory limitations. No new model was deployed.

The baseline's original 26-scene metrics reproduced exactly and its frozen hashes are unchanged. Three additional trained checkpoints and all four full evaluations are documented in [MODEL_COMPARISON.md](MODEL_COMPARISON.md). Every candidate failed the independent-field promotion gate; engineering compatibility is not field accuracy. The test-only C2 registry override existed only in the isolated AppTest process, not the real application. New weights and source-image comparisons remain local; 231 study-publication files passed the privacy audit.

## Historical product-release verification

Validation covers application/code revision `2ca115f`; this report and the README link were added afterward without changing executable code. No private imagery was used in public screenshots or browser QA.

| Check | Executed result |
|---|---|
| Development environment | Ruff lint passed; 39 Python files passed format check; byte compilation passed; **38 tests passed** |
| Clean installation | Exported committed files into an isolated temporary directory, created a fresh Python 3.13.2 virtual environment and installed `.[demo,test]` successfully |
| Clean-checkout checks | Ruff lint/format passed; **38 tests passed**; real CPU inference/GIS smoke passed; documented prediction and synthetic GeoJSON CLI commands passed |
| Clean-checkout browser | Started Streamlit on loopback and passed the complete real-Chrome public-only workflow, with off-machine browser requests blocked |
| Browser actions | Dashboard, real inference/progress, threshold adjustment from probabilities, evaluation, synthetic map layers/zoom, reference-zone generation, four-feature downloaded GeoJSON and a 390-pixel viewport |
| Browser errors | No JavaScript errors; private navigation absent; screenshots and browser record saved |
| Hosted Linux CPU CI | Python 3.12 / PyTorch 2.6.0: lint/format/compile, **38 tests**, actual public inference/GIS smoke and publication audit passed |
| Public-file review | All 127 tracked files at the validated revision passed the path/content/fingerprint audit; approximately 25.1 MB total; no private assets, personal host paths, recognized secrets or uncurated weights found |
| Documentation links | All repository-relative Markdown targets exist in the tracked publication set |
| Frozen evidence | Original checkpoint, `results/test/metrics.json` and baseline configuration hashes unchanged |

The single expected test warning is Rasterio reporting absent georeferencing on a real public scene. That absence is intentional: no farm geography is invented. Third-party license/source documents are preserved verbatim, including original whitespace.

Hosted evidence: [pull-request validation](https://github.com/Raghavaggarwal06/PestPredict/actions/runs/46815387795) and [push validation](https://github.com/Raghavaggarwal06/PestPredict/actions/runs/46815352338). Both completed successfully. [Pull request #1](https://github.com/Raghavaggarwal06/PestPredict/pull/1) retains the review history; main contains the initial policy commit until the PR is merged.

## Local Apple MPS check

An additional normal local process confirmed MPS availability and ran the unchanged model on the public mixed-vegetation scene (600×600 pixels, 360,000 valid pixels, nine inference windows). The measured run including model load took **0.83 seconds**. Its maximum absolute softmax difference from the saved CPU result was **0.000001133**, with **zero threshold-mask disagreements at 0.5** on this scene. This is a numerical compatibility check on one input, not a new accuracy result, general performance guarantee or hardware benchmark. Sandboxed processes that cannot access MPS select CPU automatically.

The fresh environment resolved Python 3.13.2, PyTorch 2.15.0, Streamlit 1.68.0, NumPy 2.5.5, Rasterio 1.5.2, Shapely 2.2.0 and pyproj 3.8.0 within the declared dependency bounds. Hosted CI separately exercised the pinned CPU PyTorch version. The development lock records the local environment; it is not a promise of identical results on every platform.

## Evidence and remaining work

- [Actual public-only screenshots](images/dashboard.png), [analysis](images/analysis.png), [evaluation](images/evaluation.png), [synthetic GIS workflow](images/gis.png) and [map detail](images/gis_map.png); [machine-readable browser record](BROWSER_QA.json).
- The original measured benchmark remains **76.33% precision, 87.58% recall, 81.57% F1, 68.87% IoU** on spatially held-out scenes in **one** German maize field. No model retraining or new dataset integration occurred.
- The model produces no positives on the synthetic geometric field at 0.5. Nonempty geographic demonstration uses an explicitly identified original synthetic reference mask. No nonempty real independently sourced public field inference/GIS example is claimed.
- Private collaborator files remain local and excluded. Display/redistribution/commercial-use permission, confirmed crop details, expert labels and independent-field validation remain outstanding. A local opt-in flag is not a public-host security boundary or permission grant.
- Vendor mission import, calibrated probabilities, operator approval, measured chemical/economic savings and autonomous application remain unvalidated. Manual polygon drawing and out-of-core GIS vectorization are future work; users can supply boundary/exclusion GeoJSON now.
- Original code/model licensing remains undecided by owner instruction. Public WeedsGalore imagery retains CC BY 4.0 rights and attribution.

The next highest-value experiment is permissioned, blinded expert annotation and evaluation on reserved independent Indiana fields before any fine-tuning. A pretrained-encoder challenger is shortlisted only; no improvement is asserted.

Subsequent status: the free teammate site is now live; current hosted checks and limits are in [DEPLOYMENT.md](DEPLOYMENT.md). The provider has since reported corn/maize through the project owner. This resolves the crop-identity question at provider-report level, while expert pixel labels, public-display/redistribution permission and independent-field validation remain outstanding. The current tool classifies imagery already captured; it does not forecast future weeds.
