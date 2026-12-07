# Financial assumptions, sources and validation ledger

Research reviewed **December 6, 2026**. No verified Indiana product price, legal application rate, whole-program compatibility or treatment efficacy is supplied. Public sources do not establish a site-specific legal treatment plan. All dollar defaults in the calculators are editable illustrative assumptions or proposed subscriptions, explicitly labeled as such.

## Sources and what each supports

| Source | Source date / review | Permitted use in this implementation |
|---|---|---|
| [Bayer Roundup PowerMAX 3 directions](https://preview1.assetsadobe.com/is/content/bayer/Roundup_PowerMAX_3_Label1ipdf) | Label code US30053528C, 11/20; retrieved 2026-12-06 | Historical product identity/formulation, EPA 524-659, glyphosate potassium salt; crop-use contexts only. Does not establish current Indiana registration, permitted rate or method. |
| [California DPR product identity report](https://apps.cdpr.ca.gov/cgi-bin/label/pir.pl?prodno=74950) | Reviewed 2026-12-06 | Independent identity cross-check; California status is not Indiana approval. |
| [EPA PPLS documentation and label lookup](https://www.epa.gov/pesticide-labels/pesticide-product-label-system-ppls-more-information) | Reviewed 2026-12-06 | Primary current/historical label lookup process. A guessed direct stamped-label URL was inaccessible; no current stamped approval was inferred. Use EPA registration lookup and actual container/current supplemental labels before treatment. |
| [2026 Weed Control Guide, Ohio/Indiana/Illinois/Missouri, sample](https://extensionpubs.osu.edu/content/sample/789.pdf) | 2026; reviewed 2026-12-06 | Regional agronomic context and limitations, coauthored by Purdue weed scientists. Public sample is incomplete; it explicitly does not replace product labels. No rates or efficacy tables copied into the app. |
| [2025 Purdue Crop Cost & Return Guide](https://ag.purdue.edu/commercialag/home/wp-content/uploads/2023/11/id166_2025-november-2024.pdf) | November 2024 estimates; reviewed 2026-12-06 | Budget methodology: costs vary with inputs/location/time. Aggregate pesticide budgets cannot be treated as a specific herbicide's invoice price. |
| [USDA NASS Agricultural Chemical Use Program](https://www.nass.usda.gov/Surveys/Guide_to_NASS_Surveys/Chemical_Use/index.asp) | Reviewed 2026-12-06 | Observed use statistics; not product price quotes, legal prescriptions or efficacy for this field. |
| [Ohio Farm Custom Rates 2026, OSU June 26 summary](https://bpb-us-w2.wpmucdn.com/u.osu.edu/dist/9/29991/files/2026/06/Ohio-Farm-Custom-Rate-Summary-2026-June-26.pdf) | 2026-06-26; reviewed 2026-12-06 | Self-propelled spraying survey: $10.63/ac mean, $10 median, 105 responses. Ohio survey context only; not an Indiana or drone rate. Not used as a calculator default. |
| [FBN supplier listing](https://www.fbn.com/direct/product/roundup-powermax-3) | Investigated 2026-12-06 | Listing redirected to a regional storefront; no transferable Indiana purchase quote retained. Price stays null. |

The maintainable structured catalog is `src/pestpredict/finance/herbicides.json`. It contains dated source links, active ingredients, EPA registration, formulation, qualified crop contexts, restrictions, identity verification status and explicit null price/source/verification fields. One sourced identity is seeded; additional products can be added only when supported. Custom entries remain unverified. “Source-verified identity” never means approved treatment. Neither crop nor weed selection automatically selects a product or rate.

## Assumption classes

- **User-supplied example:** 320 acres, 20% proposed treatment, $20/treated-acre herbicide expense, $15/field-acre conventional service, $18/field-acre targeted service. No actual herbicide application rate or physical quantity is implied.
- **Proposed subscription hypotheses:** Pilot 25 total evaluation acres, Starter $149/200 acres + $0.50, Professional $399/1,000 + $0.30, negotiated Enterprise. No market-validation claim.
- **Illustrative operational costs:** farmer advanced costs default zero (explicitly omitted, not verified absent); operator labor/equipment/energy/travel and manually entered subscription; all SaaS compute/storage/support/payment/overhead and acquisition line items in `business_example.json`. None are benchmarked or supplier quotes.
- **User-supplied investment range:** $5,000–$6,000 drone budget; illustrative midpoint $5,500. No validated multispectral equipment specification or quoted total ownership cost.
- **Hypothetical scenarios:** coverage/service-price sensitivity, missed-weed/re-treatment stress, adoption 0.5×/1×/2×, usable fraction and reserve policy. No observed demand, yield effect or performance claims.

## Missing field evidence

Before trustworthy real-world estimates, obtain current Indiana/state and container/supplemental labels; exact product/SKU, formulation, trait/stage and application method; legal actual rates and tank-mix requirements from the responsible agronomist; dated purchase invoices including shipping/tax; equipment width, buffers, ground speed, turning/exclusion areas and operational area validation; farmer/operator approved treatment polygons and complete field acreage; missed weeds/false positives and re-treatment frequency; weed control and yield outcomes against a conventional comparison.

Interview Nick Grott and other operators only with appropriate authorization. Collect invoice billing basis, minimum/mobilization, field/job size distribution, customer/job counts, conventional versus targeted premiums, chemical ownership, flight/scouting/travel/labor/equipment/energy costs, actual mapped versus treated acres, raw-image versus orthomosaic workflow, season length, downtime, turnaround and support needs. No interviews have been conducted by this implementation.

For SaaS, benchmark processing on representative authorized data and actual resource prices; include failed jobs, idle reserved compute, storage/retention/backup/bandwidth, support, development and payment invoices. Validate capacity and customer willingness to pay. For acquisition, obtain drone/sensor/equipment/insurance quotes, qualified pilot/compliance costs, farmer consent/compensation, annotation/QA and usable output estimates, independently labeled field diversity and **explicit commercial training rights**. For cash planning, enter taxes, working capital, collection timing, debt, capex, existing cash and equipment-attributable incremental benefits.

Keep real quotes, interviews, imagery, coordinates, agreements, runtime configurations and telemetry in ignored authorized private storage. Replace assumptions in the UI or upload a validated configuration; export a dated report and record observation count/range privately. Re-run sensitivity after calibration. No public analytics collection is added.

## Verification and scope

Run:

```bash
python -m pytest -q
ruff check src scripts app tests
ruff format --check src scripts app tests
python scripts/smoke_test.py
python scripts/hosted_smoke.py
python scripts/check_public_assets.py
```

Optional real-browser QA: `python scripts/financial_browser_smoke.py --url http://127.0.0.1:8502` against a loopback public app. It blocks off-machine browser requests and verifies input editing, charts, negative savings, exports and mobile display. The internal app is validated separately through Streamlit AppTest. See `FINANCIAL_VALIDATION.md` for the recorded run.

The implementation provides functional calculators and local instrumentation. It does not implement payment collection, production billing metering, account authentication, treatment approval, equipment execution, field-trial evidence or remote private hosting. The feature branch must be reviewed/merged before production deployment; public-hosted app configuration is unchanged.
