# Proposed SaaS pricing model

The public app contains farmer/operator partial budgets only. Run the **separate local internal application** for subscriptions, SaaS profitability, data acquisition and reserves:

```bash
PESTPREDICT_INTERNAL_FINANCE=1 python -m streamlit run app/internal_finance.py \
  --server.address 127.0.0.1 --server.port 8503 --server.headless true \
  --browser.gatherUsageStats false
```

Public hosted mode (`PESTPREDICT_HOSTED=1`) blocks the internal app even with opt-in set. This app has no remote authentication and must remain on loopback. Do not add it to Render's public blueprint. Remote use requires a separately authenticated private deployment.

## Hypotheses, not market-verified prices

| Plan | Monthly period price | Mapped acres included | Extra mapped acre |
|---|---:|---:|---:|
| Pilot | Free evaluation | 25 total per evaluation | Hard limit; no automatic overage |
| Starter | $149 | 200 | $0.50 |
| Professional | $399 | 1,000 | $0.30 |
| Enterprise | Negotiated; no assumed price | Configurable | Configurable |

Pilot offers no production-service guarantees and does not renew its allowance each active month. Its cumulative acreage limit is enforced within the supplied evaluation scenario. This simulator is not a customer account ledger: actual repeated evaluations must be controlled by production account usage records.

Use uploaded orthomosaics as the base service assumption. Raw-image photogrammetry/stitching has separately configurable price and cost per raw acre; raw acres must be a subset of mapped acres. Mapped acres never derive from actual sprayed acres. The calculator does not implement subscriptions, payments, entitlements or a production billing backend.

## Configuration without code

The internal app exposes a JSON configuration editor, upload/load, validate/apply, and download of the full configuration. Edit plans, price, included acreage, period length in months, overage, cohorts, active months, cost ledger, scenarios, acquisition line items and reserves. Validation rejects invalid inputs before applying changes. Nothing is automatically written to disk. Save real configurations in `.private/` or another authorized private location; never commit them.

`finance/business_example.json` is a deliberately public illustrative seed, not confidential company data. Changing a downloaded JSON file does not require Python code changes. Uploading it restores that scenario. `finance/saas.py` holds typed Plan/Cohort/SaaSCosts models and pure formulas.

## Billing formulas and seasonality

For each billed period, fee = base_price + max(0, mapped_acres − allowance) × overage_rate. Allowance resets each period, unused acres do not roll over. A final partial period pays the full period price and receives that period allowance. Active months are integers 0–12, with constant mapped usage/active month per cohort. A cohort multiplies invoices and usage by operator count; each operator has their own allowance. No pooling between operators.

Annual recurring base = sum of billed period base charges across cohorts. Annual usage revenue = sum of overages. Optional annual stitching revenue = raw acres × stitching price. Annual revenue is their sum. The dashboard divides annual totals by 12 for comparable **monthly equivalents**, including off-season overhead. It also reports recurring revenue per active month; neither figure is observed contracted MRR. This is not a dated monthly cash-flow forecast and does not account for actual customer start dates, churn, refunds, AR or uneven seasonal workloads.

Pilot hard limit is total evaluation acres over all supplied active months. Enterprise cannot be modeled as a paying cohort until an explicit price is entered. Zero paid usage still incurs contracted base price in an active period.

## Recommendation for validation

Keep these plans as interview hypotheses until measured processing/support costs and willingness to pay are known. Offer the limited evaluation for authorized orthomosaics; test active-month paid plans with operators before promising year-round retainers or service guarantees. Keep stitching separately quoted until benchmarked. Do not call these optimal or validated market prices.

At the proposed monthly prices, Starter costs $149+$0.50(a−200) above 200 acres. Professional costs $399 through 1,000 acres. Their cost crossover below 1,000 acres is **700 mapped acres per monthly period**; above that, Professional is less expensive under these price-only assumptions. This arithmetic is not evidence of customer value or viable margins.

See [inference model](INFERENCE_COST_MODEL.md) for costs/margins and [financial assumptions](FINANCIAL_ASSUMPTIONS.md) for missing evidence. Tests cover boundaries, overages, seasonality, partial periods, Pilot limits and Enterprise missing price.
