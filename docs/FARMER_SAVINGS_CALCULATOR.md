# Farmer savings calculator

Open **Farmer Savings** in the existing Streamlit workspace. This is a prospective partial budget in USD and US acres, not a chemical recommendation, realized savings claim or yield-equivalence model. All example prices are editable. No herbicide rate is suggested.

## Implementation and inputs

`src/pestpredict/finance/farmer.py` contains frozen typed input records and pure calculations; `common.py` validates finite values and compatible units. `financial_ui.py` provides the public UI, charts, advanced costs and assumption-rich JSON/CSV downloads. The existing inference and GIS APIs remain intact.

Start with crop, optional primary weed, field acres, proposed coverage, herbicide expense and the two service prices. Results update beside the inputs on desktop and below them on mobile. **Advanced assumptions** contains state, product/rate/units, growth stage/trait, timing, billing basis, applications, minimums, operational costs and economic risk allowances. **Use map data or treatment acres** contains alternate area entry and GIS imports. Detailed breakdown, sensitivity, exports and sources are expandable. See [UX research and screenshots](CALCULATOR_UX_RESEARCH.md). The default expense-only example is $20 per treated acre, with **no implied physical application rate**. Switch to actual purchase price and product rate to quantify product usage. Additional herbicides and adjuvants use independently entered prices/rates/units; tank-mix compatibility is not inferred. Missing price/rate blocks calculation instead of silently becoming zero. An explicit entered zero is allowed.

Units distinguish US fluid ounces from weight ounces. US gallon = 128 US fluid ounces = 4 US quarts = 8 US pints = 3.785411784 L; pound = 16 weight ounces. Mass and volume cannot be mixed without separately verified density. Inputs represent product, not active-ingredient equivalents. A user changing units must re-enter the corresponding quantity; incompatible combinations are rejected.

## Exact formulas

Let A be field acres, t proposed coverage in [0,1], N applications, q_j actual product units per treated acre, p_j price per purchased unit, and u_j the conversion factor from application unit to purchase unit. Chemical cost per acre is h_j = p_j q_j u_j. Let Hs sum selective lines and Hb sum whole-field lines. Whole-field lines represent residual/broadcast requirements and do not shrink with t.

- Conventional chemical = A N (Hs + Hb).
- Conventional application = A N f_c, where f_c is fee per field acre per application.
- Conventional total C = A N (Hs + Hb + f_c) + O_c, with O_c other seasonal conventional costs.
- AI chemical = A N (Hs t + Hb).
- AI service S(t) = N max(M, f_t A b(t)), where M is the minimum **per application**, f_t fee per billed acre, b(t)=1 for field-acre billing and t for treated-acre billing. A planned visit still incurs its minimum at t=0.
- Mapping/operations F = A m + scouting_total + extra_labor_fuel + other_incremental. These are seasonal amounts, not multiplied by N.
- Expected additional treatment R = A × field_share_retreated × probability_of_event × all_in_cost_per_retreated_acre. One optional extra seasonal event; rate and probability are user assumptions.
- Missed-weed economic loss allowance L = A × entered_loss_per_field_acre. This is an explicit hypothetical allowance, not an inferred model error rate or measured yield effect.
- AI total T(t) = A N (Hs t + Hb) + S(t) + F + R + L.
- Dollar savings D = C − T(t); percentage = 100D/C, undefined when C=0.
- Avoided quantity for selective product j = A N (1−t) q_j, in its **own** application unit; whole-field quantity avoided = 0. Do not sum different products or units. Expense-only budgets have no physical quantity estimate.
- Break-even coverage = supremum t∈[0,1] such that T(t)≤C, found by 70-step monotone bisection. If even t=0 is unaffordable, return no threshold. If t=1 remains affordable, show 100%. This is an affordability boundary, and does not guarantee strictly positive savings; inspect D.
- Additional service-fee headroom total = D; per field acre per application = D/(A N). Negative headroom means costs need to fall. This is the **additional** fee above the entered invoice, not the entire maximum fee.
- Maximum total targeted service invoice = C − (T(t) − S(t)). A negative maximum means non-service costs alone exceed the conventional budget.

The coverage threshold holds all other assumptions fixed, including risk allowances. No threshold is an agronomic decision rule. Financial arithmetic keeps full precision; display rounds USD to cents (half up after removal of floating-point noise). CSV/JSON retain unrounded numeric results.

## Complete illustrative example

320 acres; 20% proposed treatment = 64 acres per application; $20 chemical expense per treated acre; one application; conventional $15/field acre; AI-assisted $18/**field** acre; no minimum or other costs; no whole-field chemical lines; no re-treatment/loss allowance.

| Component | Conventional | AI-assisted |
|---|---:|---:|
| Chemical expense | $6,400 | $1,280 |
| Service invoice | $4,800 | $5,760 |
| Total | **$11,200** | **$7,040** |

Savings = **$4,160 (37.142857…%, displayed 37.14%)**. Chemical expenditure potentially avoided = $5,120. Physical quantity cannot be established without the actual rate/product units. Break-even treatment coverage = **85%**: (11,200−5,760)/6,400. Additional premium headroom = **$13/field acre/application** ($4,160 total); maximum total AI service = $9,920, or $31/field acre, at zero savings. At 100% coverage, savings = **−$960**; at 0% coverage the modeled AI total remains $5,760 because billing is on field acres.

## Treatment-area integration

Manual estimates accept percentage or acres. Active GIS imports use the actual saved `candidate_area_m2` and `valid_eligible_field_area_m2` summary from Treatment Zones, including saved filters/buffers/merging/exclusions. The UI requires explicit confirmation to use eligible mapped area as the scenario field denominator. A partial imagery footprint is not total farm acreage. Summary coverage never comes from `flagged_pixel_share`.

An uploaded summary can use the same schema. Uploaded RFC 7946 WGS84 polygon GeoJSON is dissolved before area measurement, preserving holes and counting overlap once, using the existing local equal-area projection. GeoJSON alone needs manual field acreage and cannot establish containment within the field. Invalid geometries, incompatible CRS, >5,000 polygons, >2 MiB uploads and treatment area exceeding field area are rejected. No invented coordinates or imagery are needed. Reports retain scalar area provenance, not geometries or source file paths.

## Sensitivity, evidence and limits

Coverage sensitivity spans 0%, 10%, 20%, 40%, 60%, 80%, 100% and service price ×0.8/1/1.2. Separate hypothetical stress cases replace missed-weed losses with $0/$5/$15 per field acre and all-in extra treatment cost $0/$10/$25 on 10% of the field. They do not estimate detection performance. Advanced controls support actual expected re-treatment assumptions.

Current Indiana label compliance is never asserted. Source-verified product identity is distinguished from custom/unverified entries; missing crop context is documented in the label/source disclosure. Verify crop/trait/stage, product container label, state registration, permitted method, restrictions and current bulletins. Broadcast/residual coverage may remain necessary. Product/source provenance and warnings accompany exports.

See [Financial assumptions](FINANCIAL_ASSUMPTIONS.md) for sources and field-validation gaps. Run `.venv/bin/python -m pytest tests/test_finance.py tests/test_financial_ui.py -q`.
