# Calculator UX research and redesign

Reviewed December 6, 2026. Scope: the existing public Farmer Savings and Operator Economics pages. The teammate ML comparison is deferred; no training or model change is part of this release.

## Reference observations

The [John Deere See & Spray Premium Calculator](https://www.deere.com/en-us/products-solutions/sprayers-and-applicators/see-spray-premium-calculator) was opened and operated in Safari. These are observations of that page, not assumptions about its proprietary calculation.

| Area | Actually observed | PestPredict design decision |
|---|---|---|
| Entry | Introductory image/heading and a button leading to the calculator | Use a short heading; show our calculator immediately |
| Form | Four crop checkbox rows: Fallow, Corn, Soybean, Cotton; acreage and non-residual chemical expense beside each | Keep one searchable crop selector, field area and expense; do not reproduce its table |
| Defaults | A fresh window showed unchecked crops, disabled acreage/expense fields with 0/0.00 placeholders, US Imperial selected and savings slider at 60% | Supply clearly illustrative, immediately useful example values |
| Interaction | Selecting Corn enabled its row; deselecting Fallow disabled its inputs; slider moved from 60 to 59 with the left arrow | Use labeled native controls with live updates; no separate calculate click |
| Results | Calculate moved to a large dollar estimate, with Start Over and Download Results controls, equipment imagery and an illustrative-results disclaimer | Make dollar savings the focal point, then totals and an original two-bar chart |
| Assumptions | A non-residual cost label and a user-entered savings slider communicate major assumptions; the visible disclaimer says results vary | Use proposed treatment area explicitly; show one concise results disclaimer and expandable detailed assumptions |
| Advanced controls | No advanced-assumptions disclosure or crop dropdown was present in the inspected calculator; crops used checkboxes | Our product/rate and operational detail needs its own progressive disclosure |
| Narrow view | Safari Responsive Design Mode, 390×844: savings slider and result block fit the narrow column, actions wrapped, and the equipment image moved below the savings block | Stack our inputs, results and totals vertically; retain readable labels and charts |

Two completed reference scenarios were observed: Corn, 320 acres, $20 expense, slider 60 → **$2,240** displayed; Corn, 640 acres, $20 expense, slider 59 → **$4,352** displayed. Those outputs were recorded without reverse engineering or adopting the reference formula. No detailed results chart was observed; the main visual was its savings panel and equipment photograph. A tutorial video was not reviewed. The reference mobile check covered the slider/results region, not every crop-row interaction.

The browser briefly conflicted with active user tab changes; state was refreshed before continuing. No John Deere images, markup, branding, calculations or screenshots were added to this repository.

## Existing-page audit

The farmer page previously placed state, crop, weed, growth stage, application timing, source and entry radios, product identity, four separate label warnings, chemical mode and billing controls before its results. Four equally weighted result cards put savings third. Sensitivity charts, tables and stress cases were always expanded. The operator page exposed two complete pricing forms and twenty variable-cost inputs before its result cards. Both used a large hero and repeated notices; mobile users had a long path to the result.

The pure finance engines already supported the required arithmetic, whole-field residuals, product units, per-visit minimums, extra applications, operational costs, risk allowances, negative savings and break-even calculations. GIS imports already used actual proposed candidate areas with explicit mapped-area confirmation. Those calculation modules, validation functions and reporting schema remain unchanged.

## Implemented design

Farmer has seven primary controls: crop, optional primary weed, acres, proposed coverage, herbicide expense, conventional service and AI-assisted service. The default weed is “Not specified”; selecting crop or weed never recommends a product. Results sit beside inputs on desktop: **Your estimated savings**, percentage, conventional/AI totals, a directly labeled comparison chart, herbicide expenditure avoided, treatment acres and break-even coverage. Negative savings use a warm background, a signed value and explicit higher-cost wording.

**Advanced assumptions** retains state/custom location, crop stage/trait, timing, product/custom identity, actual purchase price and product rate/units, additional herbicides/adjuvants, whole-field requirements, billed-acre basis, application count, invoice minimum, mapping, scouting, conventional extras, AI labor/fuel/other costs, additional-treatment probability/share/cost and missed-weed loss allowance. Labels/sources have a nested disclosure. Actual-price mode replaces and disables the basic expense field rather than silently adding it.

**Use map data or treatment acres** retains manual acre entry, active saved GIS summary, uploaded summary and GeoJSON. Imported/acres modes disable the manual slider and show the applied area/coverage. A GIS summary still cannot calculate until the user confirms its eligible mapped area. It never substitutes weed-pixel share. Invalid or missing inputs stop the estimate with guidance.

Separate disclosures retain detailed cost breakdown/fee headroom/physical quantities, coverage and fee sensitivity, hypothetical risk cases, assumption-rich JSON/CSV exports, formulas, provenance, labels and limitations. Detailed assumptions are calculated even while disclosures are closed.

Operator has six primary controls: jobs, monthly mapped acres, treated share, standard price, AI price and software expense. Pricing methods, package/minimum/mobilization charges, customer count and both complete variable-cost models are advanced. The visible summary reports the active billing methods and modeled cost per job. The default **$155/job remains included in both programs**. Main results distinguish additional revenue from additional contribution after costs/software, show the subscription, and identify the first job count producing a positive monthly gain. Detailed results and exports remain available, including zero-job scenarios.

Styles are scoped to the public calculator containers. White space, muted greens, one prominent result panel and directly labeled horizontal bars match the existing application. On screens narrower than 1100px all calculator columns stack; wider desktops retain the two-column form/results layout. A follow-up actual Chrome check at a 1045px window caught truncated two-column totals and verified the corrected stacked layout. The upload/privacy notice remains on imagery/GIS pages and next to the financial file uploader; the calculator has a concise results disclaimer. Local internal finance, public entry guards, model inference and GIS functions remain intact.

## Screenshots

Actual Safari captures, using illustrative public scenarios only. Browser chrome and unrelated tab titles were cropped away; screenshot content was not reconstructed. Desktop captures show the visible viewport, not the entire page. Mobile captures are the visible portion of a configured 390×844 Safari responsive viewport, with sidebar closed; no physical phone was tested.

| Page | Before | After | Mobile inputs | Mobile results |
|---|---|---|---|---|
| Farmer | [Original](images/calculator-farmer-before.png) | [Redesigned](images/calculator-farmer-after.png) | [Inputs](images/calculator-farmer-mobile-inputs.png) | [Savings](images/calculator-farmer-mobile-results.png) |
| Operator | [Original](images/calculator-operator-before.png) | [Redesigned](images/calculator-operator-after.png) | [Inputs](images/calculator-operator-mobile-inputs.png) | [Contribution](images/calculator-operator-mobile-results.png) |

[Narrow-window result check](images/calculator-farmer-narrow-results.png) shows the full cost totals after that correction.

Before captures are the previous live revision `89c0217`; after captures are the local hosted-entry preview of this redesign. Live deployment evidence is recorded separately after verification.

## Validation

The requested example remains **$11,200 conventional / $7,040 AI-assisted / $4,160 savings / 37.14% / 85% break-even**, with $5,120 herbicide expense avoided and 64 treated acres. $40 AI service gives **−$2,880**. The whole-field expense variant gives −$960; adding $2/field acre mapping gives −$1,600. Default operator additional revenue is $9,600 and additional contribution after $399 software is $9,201. Increasing AI travel from $30 to $55/job reduces contribution by $250/month; subscription and zero-job cases remain tested.

Automated regression coverage includes missing actual price/rate, product catalog failure, saved GIS-area confirmation, public/private entry boundaries, advanced costs, pricing methods, negative results, reporting and existing ML/GIS tests. Safari desktop and mobile checks confirmed native input updates, result labels, readable totals, chart marks and disclosures. Both calculators' JSON and CSV downloads were opened and parsed; farmer exports preserved provenance/label warnings, and operator exports preserved full cost inputs. Physical-device behavior and real farm economics are not established by this QA.

## Final live release

The redesign and narrow-window correction were merged through [PR #4](https://github.com/Raghavaggarwal06/PestPredict/pull/4) and [PR #5](https://github.com/Raghavaggarwal06/PestPredict/pull/5). The existing [Render website](https://pestpredict-team-demo.onrender.com/) is verified at `dc450db6a2907d2565cd9c811aa0c87c15fca8ef`, with matching public footer and Render **Deploy succeeded | Live** status. Both calculators, the negative farmer case, the operator subscription variant, and downloaded JSON/CSV reports passed actual live Chrome checks. [Structured evidence](CALCULATOR_UX_QA.json) records the exact commits, CI runs, deploy ID, results and private/source-route audit. No deployment step remains.
