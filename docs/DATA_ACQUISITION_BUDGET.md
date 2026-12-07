# Data acquisition budget and reinvestment

The separate internal app contains **Data acquisition** and **Reinvestment** pages. Use its JSON configuration editor to change all startup/campaign line items, acquisition units, expected usable output, adoption factors and reserve policies. Save private assumptions outside tracked files. The seed values are entirely hypothetical, except the user-supplied $5,000–$6,000 drone budget range; its midpoint $5,500 is not a verified equipment quote.

## Two independent strategies

Strategy A includes drone, batteries, accessories, insurance, regulatory costs, maintenance, qualified pilot labor, transportation, participating farmer compensation, agronomist annotation, processing and storage. Additional names/amounts can be added to either line-item dictionary. Strategy B includes imagery purchase by dataset, flight **or** acre, plus annotation, cleaning, contracts/licensing, expert verification and georeferencing quality checks. The selected purchase basis uses the corresponding quantity; do not multiply price by all three quantities.

Both require permission, ownership, consent, and explicit commercial ML training rights. These are documented prerequisites even when the budget can be explored with rights unconfirmed. A `rights_confirmed` scenario flag is a user assertion, not a legal verification or an acquisition authorization. **Buying imagery does not automatically grant training rights.** Review agreements, redistribution, derivative-model rights, privacy, retention and expert labeling before collection/licensing. No purchase or collection action is performed by this calculator.

## Formulas and denominators

- Startup expenditure S = sum startup line items.
- Campaign operating O = sum campaign line items.
- Imagery purchase P = unit price × selected quantity (datasets/flights/acres).
- Total first-campaign budget B = S + O + P.
- Usable labeled images = supplied images × usable fraction.
- Independently labeled fields = supplied independent field count × usable fraction.
- Usable training acres = supplied acres × usable fraction.
- Each unit cost = B / corresponding usable output, undefined at zero output.
- Relative strategy cost = B_collect − B_license; positive means collection is more expensive in the entered campaign.

Outputs use expected usable counts, which may be fractional. The common usability fraction is a planning simplification; if image, field and acre attrition differ, run separate scenarios or supply already filtered denominators with fraction 1. Repeat-date scenes from one field are not independent fields. These budgets do not establish comparable crop/weed diversity, GSD, positional accuracy, label reliability or model value. Capital purchases are charged in full to the first campaign; subsequent campaigns can set startup to zero. Depreciation/resale value and financing are not automatically modeled.

## Exact illustrative comparison

500 collected/licensed acres, 1,000 images, 10 independently labeled fields, 80% usable fraction in each strategy → 400 usable acres, 800 usable labeled images, 8 expected usable independent fields.

| Metric | A: collect | B: license |
|---|---:|---:|
| Startup | $7,000 | $0 |
| Campaign cost excluding imagery purchase | $3,900 | $3,000 |
| Imagery purchase | $0 | $2,500 ($5 × 500 acres) |
| Total | **$10,900** | **$5,500** |
| Per usable training acre | $27.25 | $13.75 |
| Per independent labeled field | $1,362.50 | $687.50 |
| Per usable labeled image | $13.625 | $6.875 |

A startup: drone 5,500 + batteries 600 + accessories 300 + insurance 400 + compliance 200. A campaign: maintenance 200 + pilot 1,000 + transport 300 + farmer 500 + annotation 1,500 + processing 300 + storage 100. B campaign: annotation 1,500 + cleaning 500 + contracts 500 + verification 300 + georeferencing QA 200. Difference **$5,400**, without assuming matched data quality or rights. Rights remain unconfirmed in both examples.

## Cash reserves, funding and payback

Monthly cash after adjustments K = operating profit + signed cash adjustments. Enter negative adjustments for tax, debt principal, capex, working capital, collection delays and owner drawings as applicable; positive adjustments for other cash receipts. Profit does not equal cash automatically. This scenario treats annualized monthly equivalents as a steady planning approximation, not a dated liquidity forecast.

Available cash V = max(0,K). Data reserve = V d, R&D reserve = V r, contingency reserve = V c; fractions d+r+c≤1. Unallocated = V(1−d−r−c). A loss reserves no cash and is still shown as a deficit.

Months to fund equipment = ceil(max(0, equipment cost−already retained equipment cash)/monthly data reserve); no finite result if reserve=0 and funding remains. Already fully funded gives zero months. **Economic payback** = equipment cost / separately entered positive incremental monthly cash benefit attributable to that equipment; zero/unestablished benefit gives unknown payback. Funding time is not proof of equipment return on investment.

Connected to the SaaS example, with 40% data / 30% R&D / 20% contingency, no signed cash adjustments and a $5,500 equipment target:

| Hypothetical adoption | Operators | Revenue/month equivalent | Operating cash/month equivalent | Data reserve | Equipment funding |
|---|---:|---:|---:|---:|---|
| Conservative: 0.5×, counts rounded down | 7 | $831.50 | −$108.195 | $0 | Not fundable from operations |
| Base | 15 | $1,892.50 | $624.475 | $249.79 | 23 months |
| Optimistic: 2× | 30 | $3,785.00 | $1,938.95 | $775.58 | 8 months |

Conservative rounds 10 Starter/5 Professional to 5/2, rather than seven identical average operators. Base R&D reserve = $187.3425, contingency = $124.895, unallocated = $62.4475. All economic payback periods remain unknown because no equipment-attributable incremental benefit is supplied. Changing assumptions recalculates all scenarios.

Tests cover exact startup totals, purchase units, zero usable output, rights status, reserve allocation, losses, retained cash and independent funding/payback calculations.
