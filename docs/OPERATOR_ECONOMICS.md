# Operator economics

Open **Operator Economics** in the public app. This is a monthly service contribution comparison, with user-entered costs. Gross revenue is not profit. Fixed ownership costs, tax, financing, insurance and overhead are excluded unless entered under other costs. All default values are illustrative, not observed operator economics.

The main form has six controls: monthly jobs, mapped acres, treated share, standard price, AI price and subscription. Pricing methods, customer count and all variable costs remain editable in **Advanced assumptions**. The default $155/job costs remain included and are summarized beside the form. Results emphasize additional revenue and additional contribution after modeled costs/software. Detailed results and JSON/CSV exports are expandable. See [UX research and screenshots](CALCULATOR_UX_RESEARCH.md).

## Pricing and workload

Inputs track monthly mapped field acres, job count, informational customer farm count, and actual treated share independently. The model assumes equally sized jobs. Let J be jobs, a=mapped_acres/J average field acreage per job, and t actual treated share. A repeat job on a farm is a separate job; customer count does not enter revenue arithmetic. Zero jobs require zero mapped acres but still incur the subscription expense.

`Pricing` supports these service invoices, with per-job rate f, package P, minimum M, and additive mobilization Z:

| Method | Invoice per job |
|---|---|
| field | max(a f, M) + Z |
| treated | max(a t f, M) + Z |
| minimum | M + Z |
| flat | max(P, M) + Z |
| hybrid | max(a f + P, M) + Z |

The UI makes the method explicit. Field/hybrid acreage is all field acres; treated method uses actual treated acres. Flat/minimum packages do not imply an acreage billing denominator. Conventional service treats the whole field; targeted costs use a t regardless of billed acres. A minimum is an invoice floor; mobilization is separately added after that floor.

## Cost and profitability formulas

For each service separately:

- Variable job cost V = (flight/spraying hours + scouting hours + other labor hours) × wage/hour + flight/spraying hours × equipment cost/hour + battery/energy/job + travel/job + operator-borne chemical cost/treated acre × actual treated acres + additional mapping cost/field acre × a + other cost/job.
- Gross contribution per job G = job revenue − V.
- Monthly conventional contribution = J G_c.
- Targeted monthly operating contribution = J G_t − monthly_subscription.
- Incremental profitability Δ = J (G_t − G_c) − monthly_subscription. Positive Δ means more contribution than the conventional comparison, within the entered scope.
- Minimum jobs for **positive incremental contribution** = floor(subscription/(G_t−G_c))+1 if G_t−G_c>0. Otherwise no finite threshold. This scales workload at constant average job size/costs, rather than splitting a fixed field into more jobs. If subscription overages rise with that workload, re-enter the subscription and recalculate.
- Additional premium needed/current job = max(0, subscription/J − (G_t−G_c)). This is an additive invoice amount at equality; strictly positive incremental profitability needs more than the boundary.

## Exact illustrative operator example

3,200 mapped acres/month, 10 jobs averaging 320 acres, 10 customer farms, 20% actually treated (64 acres/job). Conventional $15/field acre, targeted $18/field acre. Both services: 2 flight/spray hours, 1 other labor hour, $25/hour labor, $20/operating hour equipment, $10 energy/job, $30 travel/job. Farmer bears chemicals. No other costs. Subscription including any overage entered separately = illustrative **$399/month**, not automatically the correct invoice for 3,200 mapped acres.

Each job variable cost = 3×25 + 2×20 + 10 + 30 = **$155**. Conventional revenue/job = $4,800 and gross contribution/job = $4,645. Targeted revenue/job = $5,760 and gross contribution/job = $5,605.

Monthly conventional revenue = **$48,000**, targeted revenue = **$57,600**; variable costs = **$1,550 each**. Conventional contribution = **$46,450**. Targeted contribution after subscription = **$55,651**; incremental contribution = **$9,201**. One such job covers the fixed $399 subscription relative to conventional service. These large contributions omit unentered fixed costs and do not establish attainable demand, capacity or actual profit.

Changing targeted billing to treated acres at the same $18/ac produces just $1,152/job revenue and lower contribution than conventional spraying. The calculator exposes this outcome instead of assuming operators bill only sprayed acres.

The subscription model is separate: proposed Professional at 3,200 mapped acres in one active monthly period would cost $399 + 2,200×$0.30 = **$1,059**. Enter that total in the operator input if those terms apply; then incremental contribution in the example becomes **$8,541**. Keeping the public operator calculator's expense manual prevents exposing internal company configuration.

## Validation and calibration

Interview Nick Grott and other authorized operators about billed acres, minimums, precision packages, real annual job counts, acreage per job, field travel, image flights, chemical ownership, downtime, repeats and active months. Record quotes/dates privately. Replace illustrative values, export assumptions and compare against completed job invoices and costs. No names, field identifiers or private interviews are preloaded.

Pure calculations: `finance/operator.py`. Tests: pricing methods/minimums/mobilization, variable costs, zero jobs, negative incremental contribution, premium and job thresholds in `tests/test_finance.py`; actual UI editing in `tests/test_financial_ui.py`.
