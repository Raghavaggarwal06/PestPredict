# Inference and operating cost model

The internal SaaS dashboard uses editable assumptions, not alleged measured benchmarks. The public app exposes none of the private runtime configuration. `finance/saas.py` is independent of ML and UI. The illustrative seed labels all compute/support inputs as unmeasured.

## Cost formulas

Let A be annual mapped acres, R annual raw-image stitching acres, U operator-active-months, I invoices, and revenue Y:

- Processing = A × (inference/ac + uploaded-orthomosaic-processing/ac + extra CPU/GPU/ac) × (1 + repeated_processing_fraction).
- Storage = A × storage/ac/month × retention_months. This allocates the full retention cost to each acquired acre (steady-state unit economics), rather than forecasting storage cash expenditure by calendar month.
- Transfer = A × bandwidth/ac.
- Stitching = R × raw-stitching-cost/ac. Base inference still applies to those mapped acres after stitching.
- Support = U × support/operator/active month.
- Payment cost = Y × payment_fraction + I × payment_fee/invoice.
- Variable cost V = processing + storage + transfer + stitching + support + payments.
- Gross profit = Y − V; gross margin = 100(Y−V)/Y, undefined at zero revenue. Loss margins can be negative; they are not clipped.
- Fixed annual cost F = 12 × (hosting + database + backup + monitoring + development/maintenance + other fixed overhead per month).
- Operating profit = Y − V − F. Monthly equivalent = annual result/12.
- Break-even operators = ceil(monthly fixed / average monthly gross contribution per operator), holding cohort mix, season length and usage fixed; undefined when no positive contribution. At equality, operating profit is zero, not positive.
- Average variable cost/processed mapped acre = V/A; revenue/mapped acre = Y/A. Both are undefined at A=0. These denominators count the original mapped usage once; expected repeat compute increases the numerator.

The simulator models expected repeat load separately. Measured telemetry already includes actual failed/repeated jobs: do not add the same failures twice during calibration. CPU/GPU extra costs should only cover distinct resources; do not double-count compute already included in inference/ac. Payment fees for separately invoiced stitching need additional invoice counts/costs if not bundled.

## Complete illustrative SaaS example

10 Starter operators × 200 mapped acres/active month and 5 Professional × 1,200; each active 6 months/year. Uploaded orthomosaics only; no stitching revenue/cost. Proposed monthly plans produce annual base **$20,910**, overage **$1,800**, revenue **$22,710**; 48,000 annual mapped acres.

Illustrative costs: inference $0.05/ac, uploaded-orthomosaic processing $0.02/ac, 10% repeat load, storage $0.002/ac/month for 12 months, transfer $0.01/ac, support $10/operator/active month, payment 3%+$0.30/invoice. These are editable examples, **not** observed costs or vendor quotes.

Annual processing $3,696 + storage $1,152 + transfer $480 + support $900 + payment $708.30 = **$6,936.30 variable costs**. Monthly equivalent revenue **$1,892.50**, variable **$578.025** (display $578.03), gross profit **$1,314.475** (display $1,314.48), gross margin **69.457067…%**. Fixed costs/month: hosting 50 + database 20 + backup 10 + monitoring 10 + development 500 + other 100 = **$690**. Monthly equivalent operating profit **$624.475** (display **$624.48**). Approximate break-even operator count = **8** at this mixed-cohort contribution. Revenue/mapped acre $0.473125; variable cost/mapped acre $0.14450625.

Inference sensitivity multiplies inference/ac by 0, 0.5, 1, 2 and 5, keeping other costs fixed. Zero is a mathematical scenario, not a free-compute claim.

## Optional local measurement

```bash
export PESTPREDICT_TELEMETRY_DIR=.private/inference-costs
# Set this from the actual resource quote; no benchmarked value is supplied.
export PESTPREDICT_COMPUTE_USD_PER_HOUR=YOUR_ACTUAL_HOURLY_PRICE
python scripts/predict.py --help
# Run the normal prediction CLI or local Field Analysis workflow.
```

`telemetry.measured_inference` wraps the existing `predict_raster` without changing its call signature, return metadata, model outputs or failure semantics. With telemetry disabled (default), it calls straight through. Hosted mode always disables it. Each enabled invocation records one local UUID JSON file, including failures. Existing model/GIS regression tests check output preservation.

Recorded allowlisted scalars: random job ID, UTC completion time, input dimensions when readable, pipeline duration, process lifetime peak RSS, actual successful device/resource type, success/failure, configured compute USD/hour, estimated compute cost = duration/3600 × hourly price, and valid mapped acreage when measurable. Failed resource type is unknown if selection did not complete. RSS is process high-water memory, not per-job allocation or a device-memory benchmark. Duration includes model loading/inference/output writing, excludes optional post-run footprint measurement and telemetry IO. Cost assumes the configured resource is charged for that measured duration; idle reservation/minimum billing and other resources need separate costs.

Valid acreage uses the generated georeferenced mask's valid support, polygonized and measured with the existing local equal-area projection. It is imagery-support acreage, not a surveyed farm boundary. Optional footprint measurement is bounded to ≤1,000,000 pixels; pixel-space inputs, failures and larger inputs report **unknown** acreage rather than inventing GSD or extrapolating a partial footprint. Use GIS validated area or an external benchmark for larger jobs. Telemetry save/area failures must not make a successful inference fail.

Records contain **no paths, filenames, coordinates, imagery, model inputs or exception messages** and are never sent to analytics. Files are local mode 0600. The opt-in directory must be private/ignored; use the `.private/` path above. The internal Inference measurements view summarizes up to the latest 1,000 records by UTC month, reports incomplete price/area explicitly, and permits a private CSV download. Reprocessed acres in measurements are resource workload, not necessarily unique billable acres. Billing usage deduplication is outside this simulator.

## Calibrate from observations

Benchmark representative authorized orthomosaics by image dimensions, sensor channels, valid acreage, resource type, successes and failures. Capture actual infrastructure invoices and reserved idle hours, storage retention, transfers, support time and payment schedules privately. Reconcile all job costs (including failures) against successful billable mapped acres. Replace the JSON assumption ledger with observed averages and ranges; retain date/sample size/resource details outside the public repository. Re-run margins and sensitivity before pricing commitments.
