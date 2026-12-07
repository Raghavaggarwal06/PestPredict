# Financial-system validation

Validated December 6, 2026 on local Python 3.13, Streamlit 1.68 and headless Chrome. All browser inputs were the public illustrative examples. No private agricultural imagery, coordinates, customer financial configuration or credentials were used for this feature's validation.

## Automated results

- `python -m pytest -q`: **100 passed**, one existing Rasterio non-georeferenced public-image warning. Includes existing ML/GIS tests and 54 new financial/business/UI and publication cases.
- `ruff check src scripts app tests`: passed.
- `ruff format --check src scripts app tests`: passed, 60 Python files formatted.
- `python -m compileall -q src scripts app`: passed.
- `python -m pip check`: passed.
- `python scripts/smoke_test.py`: actual CPU model inference and synthetic GIS export passed.
- `python scripts/hosted_smoke.py`: hosted inference, saved-probability thresholding, synthetic reference export, session clearing and private-view blocking passed. Observed process peak RSS about 726 MiB is a measurement of this local process, not a cloud cost or deployment-capacity guarantee.

The tests cover farmer formulas, unit conversion and unit changes, missing prices, zero/full treatment, minimum charges, multiple chemical lines, whole-field residuals, negative savings, break-even coverage and service headroom, risk allowances, invalid inputs, sensitivity, each operator pricing method, mobilization, contribution and job thresholds, subscription overages/seasonal periods/Pilot limits/Enterprise quotes, zero/negative gross margins, data-acquisition line items and denominators, reserves/cash/funding/payback, label warnings, GeoJSON unions/holes/malformed inputs, actual mask-valid acreage, local telemetry success/failure/privacy, public/internal access boundaries, actual input changes, GIS denominator confirmation and business-config editing.

## Real browser

With loopback public and separate internal servers running:

```bash
python scripts/financial_browser_smoke.py \
  --url http://127.0.0.1:8502 --internal-url http://127.0.0.1:8503
```

Passed in headless Chrome with off-machine browser requests blocked:

- Farmer $4,160 savings, 85% break-even, rendered cost and sensitivity charts.
- Changing AI service fee to $40/field acre changes savings to −$2,880; reverting restores $4,160.
- Downloaded JSON includes inputs, area method, source context and label warnings; downloaded CSV contains the independently checked result.
- Desktop form/results inspected; 390px mobile view inspected after closing the sidebar, no horizontal page overflow.
- Operator default example produces $9,201 incremental contribution with its explicit manual $399 subscription input.
- Internal SaaS default displays $624.48 monthly-equivalent operating profit; collection/licensing pages display $10,900/$5,500; reinvestment page renders.
- No JavaScript errors or Streamlit exceptions.

Screenshots and machine-readable browser result were generated in `/tmp/pestpredict-financial-qa` for local review, outside the publication set. Run the script to reproduce them. Financial figures are illustrative and do not validate actual agronomic efficacy, Indiana prices, field performance, market demand or benchmarked inference cost.

## Publication and integration checks

The change adds public farmer/operator pages and a separate opt-in internal entry. It does not change published model metrics, model parameters, GIS algorithms or the Render public hosting entry/configuration. Inference receives only a disabled-by-default, local-only measurement decorator. Existing regression and smoke checks preserve working outputs.

Before commit, the complete staged publication set was reviewed and checked with `git diff --cached --check` and `python scripts/check_public_assets.py`. The publication checker also distinguishes web source URLs from local home paths while retaining credential checks. Only code, source-backed catalog data, explicitly illustrative configurations, tests and documentation are included. Private runtime assumptions, imagery, field geography, telemetry, credentials and browser captures are excluded. A normal feature-branch push is used, without force-pushing or changing the existing product branch.

## Public Render deployment follow-up

The financial pages were subsequently merged by PR #2 and deployed to the existing Render URL at runtime revision `89c0217a219b3c6cab213ec2dacdd6f63154d610`. Actual Safari HTTPS verification covered both calculators, positive/negative estimates, dropdowns, charts, parsed live downloads, real CPU inference, threshold changes, synthetic GIS export/import, a 390×844 responsive viewport and private-route/query protection. See [the deployment record](DEPLOYMENT.md#verification-record) and [structured live evidence](LIVE_FINANCIAL_QA.json). After deployment hardening and route-audit tests, the local suite has **109 passing tests**. Auto-deploy is Off; later documentation/test-only commits do not imply a changed running revision.
