"""Public partial budgets; confidential company settings never imported here."""

from dataclasses import asdict, replace
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from .finance.catalog import label_warnings, load_catalog
from .finance.common import UNITS
from .finance.coverage import from_summary, geojson_acres
from .finance.farmer import Chemical, FarmerInputs, calculate_farmer, sensitivity
from .finance.operator import JobCosts, Pricing, calculate_operator
from .finance.reporting import LIMITATIONS, csv_report, json_report, report

CROPS = ["Corn", "Soybeans", "Wheat", "Other/custom"]
WEEDS = [
    "Not specified",
    "Waterhemp",
    "Giant ragweed",
    "Burcucumber",
    "Horseweed/marestail",
    "Palmer amaranth",
    "Giant foxtail",
    "Volunteer corn",
    "Other/custom",
]


def dollars(value):
    return (
        f"${Decimal(str(round(value, 8))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):,.2f}"
        if value is not None
        else "Not defined"
    )


def num(label, value=0.0, key=None, **kwargs):
    return st.number_input(
        label, min_value=0.0, value=float(value) if value is not None else None, key=key, **kwargs
    )


def downloads(record, prefix):
    a, b = st.columns(2)
    a.download_button(
        "Export assumptions & results (JSON)",
        json_report(record),
        f"{prefix}_report.json",
        "application/json",
        key=f"{prefix}_json",
    )
    b.download_button(
        "Export calculation CSV", csv_report(record), f"{prefix}_report.csv", "text/csv", key=f"{prefix}_csv"
    )


def hero(label, title, text):
    st.markdown(
        f'<div class="hero"><span class="eyebrow">{label}</span><h1>{title}</h1><p>{text}</p></div>',
        unsafe_allow_html=True,
    )


def coverage_inputs(root):
    acres = num("Field area (acres)", 320, key="farmer_acres")
    coverage = (
        st.slider(
            "Proposed treatment coverage (%)",
            0.0,
            100.0,
            20.0,
            0.1,
            help="Area proposed for treatment, including spray width and buffers. Map imports or acres entry below override this manual estimate.",
            disabled=st.session_state.get("area_source", "Manual estimate") != "Manual estimate"
            or st.session_state.get("coverage_entry", "Percentage") != "Percentage",
        )
        / 100
    )
    provenance = {"method": "manual estimate"}
    with st.expander("Use map data or treatment acres"):
        method = st.radio(
            "Treatment area source",
            ["Manual estimate", "Active PestPredict GIS output", "Upload area summary / GeoJSON"],
            key="area_source",
        )
        entry = st.radio(
            "Coverage entry",
            ["Percentage", "Acres"],
            horizontal=True,
            key="coverage_entry",
            disabled=method != "Manual estimate",
        )
        return resolve_coverage(root, method, entry, acres, coverage, provenance)


def resolve_coverage(root, method, entry, acres, coverage, provenance):
    """Resolve only candidate treatment areas; pixel weed share is never substituted."""
    if method == "Manual estimate":
        if entry == "Acres":
            treated = num("Proposed treatment area (acres)", 64)
            if acres == 0 or treated > acres:
                raise ValueError("Treatment acres must be within a positive field area")
            coverage = treated / acres
    else:
        data = None
        if method == "Active PestPredict GIS output":
            folder = Path(
                st.session_state.get("active_project", root / "samples/predictions/synthetic-field")
            )
            path = Path(st.session_state.get("zones_path", folder / "candidate_zones.geojson"))
            if st.session_state.get("zones_project", str(folder)) != str(folder):
                path = folder / "candidate_zones.geojson"
            summary_path = path.with_suffix(".summary.json")
            if summary_path.is_file():
                data = json.loads(summary_path.read_text())
            else:
                st.info("Generate candidate zones in Treatment Zones, or upload an area summary.")
        else:
            upload = st.file_uploader(
                "Candidate summary JSON or WGS84 treatment GeoJSON",
                type=["json", "geojson"],
                help="Use public or authorized data only. Files are processed on this hosting server.",
            )
            if upload:
                if upload.size > 2 * 1024 * 1024:
                    raise ValueError("Financial imports are limited to 2 MiB")
                data = json.loads(upload.getvalue())
        if data is None:
            return None
        if "type" in data:
            treated = geojson_acres(data)
            if acres == 0 or treated > acres * (1 + 1e-6):
                raise ValueError("Imported treatment area exceeds entered field area")
            coverage = min(1, treated / acres)
            provenance = {
                "method": "imported candidate GeoJSON union / manually supplied field area",
                "treatment_acres": treated,
                "field_acres": acres,
                "area_method": "local WGS84 equal-area projection",
            }
            st.warning(
                "GeoJSON alone cannot establish field containment or complete imagery coverage. Verify both with GIS."
            )
        else:
            provenance = from_summary(data)
            # Summary denominator is eligible mapped support, not the entire farm.
            if not st.checkbox(
                "Use eligible mapped area as the scenario field area; I have reviewed its extent"
            ):
                st.info(
                    "Confirm the mapped field area before calculating. Partial imagery is not whole-field acreage."
                )
                return None
            acres, coverage = provenance["field_acres"], provenance["coverage"]
        st.warning(
            "Imported zones are unvalidated candidates, not verified treatment needs. Review spray width, buffers, exclusions and residual needs."
        )
        st.write(f"Imported scenario: {acres:,.4f} acres · {coverage:.2%} coverage")
        st.json(provenance, expanded=False)
    st.caption(f"Area method: {provenance['method']}. Weed pixel share is not treatment coverage.")
    return acres, coverage, provenance


def chemical_inputs(crop, expense):
    catalog = load_catalog()
    products = catalog["products"]
    if catalog.get("unavailable"):
        st.info(
            "The optional sourced product catalog is unavailable. Use a custom entry and verify its label independently."
        )
    choices = {p["name"] + " · source-verified identity only": p for p in products}
    choice = st.selectbox(
        "Herbicide product (search by typing)",
        ["Custom / unverified"] + list(choices),
    )
    product = choices.get(choice)
    custom_name = (
        st.text_input("Custom product / program name", "Illustrative program")
        if not product
        else product["name"]
    )
    with st.expander("Product labels and sources"):
        for warning in label_warnings(product, crop):
            st.write(f"• {warning}")
        if product:
            st.json(product)
        for source in catalog["sources"]:
            st.markdown(
                f"[{source['title']}]({source['url']}) · reviewed {source['reviewed_on']} · {source['role']}"
            )
    mode = st.radio(
        "Chemical cost entry",
        ["Illustrative expense per acre", "Actual purchase price and product rate"],
        key="chemical_mode",
    )
    if mode == "Illustrative expense per acre":
        whole = st.checkbox("Keep this chemical program whole-field (residual / broadcast requirement)")
        # Expense-only budget has no physical quantity or application-rate recommendation.
        chemicals = (Chemical("Illustrative expense only", expense, "budget acre", 1, "budget acre", whole),)
        st.caption(
            "Expense-only scenario: $20/ac is the supplied example, not a verified price or application rate. Enter actual product rate to calculate physical quantity avoided."
        )
    else:
        a, b = st.columns(2)
        with a:
            pu = st.selectbox("Purchase unit", [u for u in UNITS if u != "budget acre"])
            price = num("Actual purchase price per unit ($)", None)
        with b:
            ru = st.selectbox("Application product unit", [u for u in UNITS if u != "budget acre"], index=1)
            rate = num("Actual product rate per treated acre (label / agronomist)", None)
        whole = st.checkbox("Whole-field coverage required for this product")
        chemicals = (Chemical(custom_name, price, pu, rate, ru, whole),)
    with st.expander("Additional herbicides / chemicals / adjuvants"):
        st.caption(
            "Each line uses actual product units. Whole-field lines remain broadcast. No tank-mix compatibility is inferred."
        )
        extra = st.data_editor(
            pd.DataFrame(columns=["name", "price", "price_unit", "rate", "rate_unit", "whole_field"]),
            num_rows="dynamic",
            key="chemical_lines",
            hide_index=True,
            column_config={
                "price": st.column_config.NumberColumn(min_value=0),
                "rate": st.column_config.NumberColumn(min_value=0),
                "price_unit": st.column_config.SelectboxColumn(
                    options=[u for u in UNITS if u != "budget acre"]
                ),
                "rate_unit": st.column_config.SelectboxColumn(
                    options=[u for u in UNITS if u != "budget acre"]
                ),
                "whole_field": st.column_config.CheckboxColumn(default=False),
            },
        )
        for row in extra.to_dict("records"):
            if pd.isna(row.get("price")) or pd.isna(row.get("rate")):
                raise ValueError("Every additional chemical needs actual price, rate and compatible units")
            chemicals += (
                Chemical(
                    str(row["name"]),
                    float(row["price"]),
                    row["price_unit"],
                    float(row["rate"]),
                    row["rate_unit"],
                    row.get("whole_field") is True,
                ),
            )
    return chemicals, product, catalog


def calculator_header(label, title, subtitle):
    # Scope visual rules to public calculator containers, including their mobile layout.
    st.markdown(
        """<style>
    .calculator-heading{margin:8px 0 28px}
    .calculator-heading .section-label{margin:0 0 8px}
    .calculator-heading h1{font-size:2.25rem;line-height:1.15;margin:0 0 8px}
    .calculator-heading p{color:#496353;margin:0}
    .st-key-calculator [data-testid="stMetric"]{border:0;background:transparent;padding:8px 0}
    .st-key-calculator [data-testid="stMetricValue"]{font-size:1.65rem}
    .st-key-finance_headline{background:#e7efdf;border-radius:16px;padding:24px 28px}
    .st-key-finance_savings [data-testid="stMetricValue"]{font-size:clamp(2.5rem,4vw,3.7rem);line-height:1.15}
    .st-key-finance_headline [data-testid="stMetricLabel"]{font-size:1rem;font-weight:600}
    .st-key-finance_headline_loss{background:#f7e8de;border-radius:16px;padding:24px 28px}
    .st-key-finance_headline_loss .st-key-finance_savings [data-testid="stMetricValue"]{color:#873d27}
    .st-key-calculator [data-testid="stExpander"]{border-color:#dce5d8;border-radius:10px}
    .st-key-calculator h3{font-size:1.15rem}
    @media(max-width:700px){
      .calculator-heading h1{font-size:1.85rem}
      .st-key-finance_headline,.st-key-finance_headline_loss{padding:20px}
    }
    @media(max-width:1100px){
      .st-key-calculator [data-testid="stHorizontalBlock"]{flex-direction:column;gap:.6rem}
      .st-key-calculator [data-testid="stColumn"]{width:100%;flex:1 1 100%;min-width:0}
    }
    </style>""",
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="calculator-heading"><div class="section-label">{label}</div>'
        f"<h1>{title}</h1><p>{subtitle}</p></div>",
        unsafe_allow_html=True,
    )


def comparison_chart(conventional, targeted, label):
    """Two directly labeled bars, with a zero baseline even for negative contribution."""
    st.vega_lite_chart(
        pd.DataFrame({"Program": ["Conventional", "AI-assisted"], "USD": [conventional, targeted]}),
        {
            "height": 145,
            "mark": {"type": "bar", "cornerRadiusEnd": 4, "size": 36},
            "encoding": {
                "y": {
                    "field": "Program",
                    "type": "nominal",
                    "sort": ["Conventional", "AI-assisted"],
                    "axis": {
                        "title": None,
                        "labelLimit": 120,
                        "labelFontSize": 12,
                        "ticks": False,
                        "domain": False,
                    },
                },
                "x": {
                    "field": "USD",
                    "type": "quantitative",
                    "scale": {"zero": True},
                    "axis": {"title": label, "format": "$~s", "tickCount": 4, "domain": False},
                },
                "color": {
                    "field": "Program",
                    "type": "nominal",
                    "legend": None,
                    "scale": {"domain": ["Conventional", "AI-assisted"], "range": ["#788776", "#265d42"]},
                },
                "tooltip": [
                    {"field": "Program", "type": "nominal"},
                    {"field": "USD", "type": "quantitative", "format": "$,.2f", "title": label},
                ],
            },
            "config": {"view": {"stroke": None}},
        },
        width="stretch",
    )


def farmer_page(root):
    calculator_header(
        "FARMER SAVINGS",
        "What could targeted treatment save?",
        "A clearer view of your field costs. Adjust an input to update your estimate.",
    )
    with st.container(key="calculator"):
        left, right = st.columns([1, 1.15], gap="large")
        with left:
            st.subheader("Estimate your savings")
            st.caption(
                "Illustrative starting values · USD · one application. Change advanced assumptions for your program."
            )
            a, b = st.columns(2)
            with a:
                crop = st.selectbox("Crop (search by typing)", CROPS)
                if crop == "Other/custom":
                    crop = st.text_input("Custom crop")
            with b:
                weed = st.selectbox("Primary weed (optional)", WEEDS)
                if weed == "Other/custom":
                    weed = st.text_input("Custom weed")
            try:
                area = coverage_inputs(root)
                expense = num(
                    "Herbicide expense ($ / treated acre)",
                    20,
                    disabled=st.session_state.get("chemical_mode")
                    == "Actual purchase price and product rate",
                    help="Illustrative expense, not a product rate. Actual product pricing in Advanced assumptions replaces this value.",
                )
                a, b = st.columns(2)
                with a:
                    standard = num("Conventional service ($ / field acre / application)", 15)
                with b:
                    target = num("AI-assisted service ($ / billed acre / application)", 18)
                with st.expander("Advanced assumptions"):
                    st.caption(
                        "Crop and weed describe this scenario; they do not select a product or recommend a rate."
                    )
                    state = st.selectbox("State / location", ["Indiana", "Other/custom"])
                    if state == "Other/custom":
                        state = st.text_input("Location (optional, avoid farm identifiers)")
                    stage = st.text_input("Crop growth stage / tolerant trait (where relevant)")
                    application_type = st.selectbox("Application type", ["Post-emergence", "Pre-emergence"])
                    if application_type == "Pre-emergence":
                        st.warning(
                            "Residual/pre-emergence programs may need whole-field coverage. Consult the label and agronomist; mark whole-field chemical lines where required."
                        )
                    chemicals, product, catalog = chemical_inputs(crop, expense)
                    basis = st.selectbox("AI-assisted billed acres", ["field", "treated"])
                    n = st.number_input("Applications per season", 1, 100, 1)
                    minimum = num("Minimum AI service charge per application ($)")
                    mapping = num("Mapping ($ / field acre / season)")
                    scouting = num("Scouting total ($ / season)")
                    conventional_other = num("Other conventional costs ($ / season)")
                    labor = num("Additional AI labor / fuel ($ / season)")
                    other = num("Other incremental AI costs ($ / season)")
                    rp = st.slider("Probability of an additional treatment (%)", 0, 100, 0) / 100
                    rf = st.slider("Field share needing that additional treatment (%)", 0, 100, 0) / 100
                    rc = num("All-in additional treatment ($ / re-treated acre)")
                    missed = num("Missed-weed loss allowance ($ / field acre / season)")
                    st.caption(
                        "Additional treatment cost = probability × field acres × affected share × all-in cost. Minimum invoices apply to every planned visit, including zero coverage."
                    )
                if area is None:
                    with right:
                        st.info("Review and confirm your imported field area to see an estimate.")
                    return
                acres, coverage, provenance = area
                x = FarmerInputs(
                    acres,
                    coverage,
                    chemicals,
                    n,
                    standard,
                    target,
                    basis,
                    minimum,
                    mapping,
                    scouting,
                    conventional_other,
                    labor,
                    other,
                    rp,
                    rf,
                    rc,
                    missed,
                    provenance["method"],
                )
                result = calculate_farmer(x)
            except (ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
                with right:
                    st.error(str(error))
                return
            st.caption(
                f"Using {acres:,.2f} field acres · {coverage:.1%} coverage · {n} application(s) · AI fee per {basis} acre."
            )
            if st.session_state.get("chemical_mode") == "Actual purchase price and product rate":
                st.caption(
                    "Actual product price and rate replace the basic herbicide expense. Review Advanced assumptions."
                )
        with right:
            with st.container(key="finance_headline" if result["savings"] >= 0 else "finance_headline_loss"):
                with st.container(key="finance_savings"):
                    st.metric("Your estimated savings", dollars(result["savings"]))
                percent = result["savings_percent"]
                st.write(
                    f"**{percent:.2f}% savings**"
                    if percent is not None
                    else "Savings percentage unavailable: conventional cost is $0."
                )
                if result["savings"] < 0:
                    st.write("AI-assisted treatment costs more in this scenario.")
                elif result["savings"] == 0:
                    st.write("The two programs cost the same in this scenario.")
                a, b = st.columns(2)
                a.metric("Conventional total", dollars(result["conventional_total"]))
                b.metric("AI-assisted total", dollars(result["targeted_total"]))
            st.caption(
                "Projected costs, not observed savings. No product/rate recommendation or guarantee of weed control, crop safety or yield."
            )
            st.subheader("Your cost comparison")
            comparison_chart(result["conventional_total"], result["targeted_total"], "Season cost ($)")
            st.metric(
                "Herbicide expenditure avoided",
                dollars(result["conventional_chemical"] - result["targeted_chemical"]),
            )
            a, b = st.columns(2)
            a.metric(
                "Proposed treatment acres / application", f"{result['treated_acres_per_application']:,.2f}"
            )
            be = result["break_even_coverage"]
            b.metric(
                "Break-even treatment coverage", f"{be:.2%}" if be is not None else "No affordable coverage"
            )
        breakdown = pd.DataFrame(
            {
                "Conventional": [
                    result["conventional_chemical"],
                    result["conventional_service"],
                    x.conventional_other,
                    0,
                ],
                "AI-assisted": [
                    result["targeted_chemical"],
                    result["targeted_service"],
                    result["mapping_and_operations"],
                    result["expected_retreatment"] + result["missed_weed_loss_allowance"],
                ],
            },
            index=["Chemicals", "Application", "Other / mapping", "Re-treatment / loss allowance"],
        )
        with st.expander("Detailed cost breakdown"):
            st.dataframe(breakdown.style.format("${:,.2f}"), width="stretch")
            st.metric(
                "Additional fee headroom / field acre / application",
                dollars(result["additional_fee_headroom_per_field_acre_application"]),
            )
            st.caption(
                "Fee headroom is extra to the entered AI invoice; a negative value is the required cost reduction. At break-even, savings may equal zero. Positive savings require lower costs."
            )
            for quantity in result["avoided_quantities"]:
                if quantity["unit"] != "budget acre":
                    st.write(
                        f"Potential product quantity avoided: {quantity['quantity']:,.4f} {quantity['unit']} · {quantity['name']}"
                    )
        with st.expander("Explore coverage, service prices and risk"):
            rows = pd.DataFrame(sensitivity(x))
            pivot = rows.pivot(index="coverage_percent", columns="service_multiplier", values="savings")
            pivot.columns = [f"{v:.0%} of entered AI fee" for v in pivot.columns]
            st.line_chart(pivot, x_label="Proposed treatment coverage (%)", y_label="Estimated savings ($)")
            st.dataframe(pivot.style.format("${:,.2f}"), width="stretch")
            risk_rows = []
            for missed_cost, retreat_cost in [(0, 0), (5, 10), (15, 25)]:
                r = calculate_farmer(
                    replace(
                        x,
                        missed_weed_loss_per_field_acre=missed_cost,
                        retreat_probability=1,
                        retreat_fraction=0.1,
                        retreat_cost_per_acre=retreat_cost,
                    )
                )
                risk_rows.append(
                    {
                        "Hypothetical missed-weed loss $/field ac": missed_cost,
                        "Extra treatment $/ac on 10% field": retreat_cost,
                        "Estimated savings $": r["savings"],
                    }
                )
            st.caption(
                "Stress scenarios below replace the entered loss/re-treatment allowances; they are hypothetical, not measured error rates or yield predictions."
            )
            st.dataframe(risk_rows, hide_index=True)
        context = {
            "state": state,
            "crop": crop,
            "weed": weed,
            "crop_stage": stage,
            "application_type": application_type,
            "area_provenance": provenance,
            "product_identity": product,
            "label_warnings": label_warnings(product, crop),
            "sources": catalog["sources"],
        }
        with st.expander("Export this estimate · JSON / CSV"):
            st.caption("Includes every calculation input, area provenance, product sources and limitations.")
            downloads(report("farmer", x, result, context), "farmer")
        with st.expander("How this estimate works · sources and limitations"):
            st.write(LIMITATIONS.replace("partial budget", "cost estimate"))
            st.write(
                "Conventional cost = field acres × applications × (chemical expense + conventional service price) + other costs. AI-assisted cost includes coverage-adjusted chemicals, service invoices, mapping, labor and entered risk allowances. Savings = conventional cost − AI-assisted cost."
            )
            st.write(
                "Whole-field chemical lines stay broadcast. Crop/weed selections never establish label approval or effectiveness. Expense-only inputs do not imply physical product quantities."
            )
            st.json(provenance, expanded=False)
            for warning in context["label_warnings"]:
                st.write(f"• {warning}")
            for source in catalog["sources"]:
                st.markdown(
                    f"[{source['title']}]({source['url']}) · reviewed {source['reviewed_on']} · {source['role']}"
                )


def pricing_widgets(prefix, rate):
    method = st.selectbox(
        "Pricing method", ["field", "treated", "minimum", "flat", "hybrid"], key=prefix + "method"
    )
    flat = num("Flat package ($ / job; additive for hybrid)", 0, prefix + "flat")
    minimum = num("Minimum service invoice ($ / job)", 0, prefix + "minimum")
    mobilization = num("Mobilization charge ($ / job, added after minimum)", 0, prefix + "mobilization")
    return Pricing(method, rate, flat, minimum, mobilization)


def costs_widgets(prefix):
    defaults = {
        "flight_hours": 2,
        "scouting_hours": 0,
        "other_labor_hours": 1,
        "labor_per_hour": 25,
        "equipment_per_flight_hour": 20,
        "energy_per_job": 10,
        "travel_per_job": 30,
        "chemical_per_treated_acre": 0,
        "mapping_per_field_acre": 0,
        "other_per_job": 0,
    }
    labels = [
        "Flight / spraying time (hours / job)",
        "Scouting time (hours / job)",
        "Other labor (hours / job)",
        "Labor ($ / hour)",
        "Equipment ($ / flight or spray hour)",
        "Battery / energy ($ / job)",
        "Travel ($ / job)",
        "Operator-borne chemicals ($ / treated acre)",
        "Additional mapping ($ / field acre)",
        "Other ($ / job)",
    ]
    return JobCosts(**{k: num(label, v, prefix + k) for (k, v), label in zip(defaults.items(), labels)})


def operator_page():
    calculator_header(
        "OPERATOR ECONOMICS",
        "Does precision service pay?",
        "Compare monthly revenue, modeled job costs and software in one view.",
    )
    with st.container(key="calculator"):
        left, right = st.columns([1, 1.15], gap="large")
        with left:
            st.subheader("Estimate your monthly return")
            st.caption("Illustrative starting values · USD · equal-sized jobs.")
            a, b = st.columns(2)
            with a:
                jobs = st.number_input("Monthly jobs", 0, 100000, 10)
            with b:
                acres = num("Monthly mapped field acres", 3200, "op_acres")
            coverage = st.slider("Actual treated share of mapped acreage (%)", 0, 100, 20) / 100
            a, b = st.columns(2)
            with a:
                standard = num(
                    "Standard service price ($ / acre)",
                    15,
                    "op_c_rate",
                    help="Per field acre by default. Advanced pricing can use treated acres or a package instead.",
                )
            with b:
                target = num(
                    "AI-assisted service price ($ / acre)",
                    18,
                    "op_t_rate",
                    help="Per field acre by default. Advanced pricing can use treated acres or a package instead.",
                )
            subscription = num("Monthly software subscription + overage ($)", 399, "op_subscription")
            with st.expander("Advanced assumptions"):
                customers = st.number_input("Customer farms", 0, 100000, 10)
                st.subheader("Conventional pricing")
                conventional = pricing_widgets("op_c_", standard)
                st.subheader("AI-assisted pricing")
                targeted = pricing_widgets("op_t_", target)
                st.caption(
                    "Field / hybrid use field acres; treated uses treatment acres. Flat and minimum methods use their entered job charge instead of the main per-acre price. Mobilization is added after the invoice minimum."
                )
                with st.expander("Conventional variable costs"):
                    cc = costs_widgets("op_cc_")
                with st.expander("AI-assisted variable costs"):
                    tc = costs_widgets("op_tc_")
            st.caption(
                f"Pricing: conventional {conventional.method} · AI-assisted {targeted.method}. Treated area: {acres * coverage:,.2f} acres/month."
            )
            try:
                r = calculate_operator(acres, jobs, coverage, conventional, targeted, cc, tc, subscription)
            except ValueError as error:
                with right:
                    st.error(str(error))
                return
            if jobs:
                st.caption(
                    f"Modeled job costs: {dollars(r['conventional_variable_cost_per_job'])} conventional · {dollars(r['targeted_variable_cost_per_job'])} AI-assisted. Edit in Advanced assumptions."
                )
        with right:
            with st.container(
                key="finance_headline" if r["incremental_profitability"] >= 0 else "finance_headline_loss"
            ):
                with st.container(key="finance_savings"):
                    st.metric("Additional monthly contribution", dollars(r["incremental_profitability"]))
                st.write("After modeled job costs and software, compared with conventional service.")
                if r["incremental_profitability"] <= 0:
                    st.write(
                        "AI-assisted service does not produce greater monthly contribution under these assumptions."
                    )
                a, b = st.columns(2)
                a.metric(
                    "Additional monthly revenue",
                    dollars(r["monthly_targeted_revenue"] - r["monthly_conventional_revenue"]),
                )
                b.metric("Monthly subscription", dollars(subscription))
            st.caption(
                "Projected contribution, not net profit. Excludes unentered ownership costs, tax and financing; results depend on your assumptions."
            )
            st.subheader("Monthly contribution comparison")
            comparison_chart(
                r["monthly_conventional_contribution"],
                r["monthly_operating_contribution"],
                "Contribution ($)",
            )
            threshold = r["minimum_jobs_for_incremental_profit"]
            st.metric(
                "Break-even jobs · first positive monthly gain",
                str(threshold) if threshold is not None else "No finite threshold",
            )
            st.caption(
                "Holds average job size and unit costs constant. Counts jobs, not unique customers. Subscription remains payable at zero jobs."
            )
        with st.expander("Detailed monthly breakdown"):
            st.metric("AI-assisted monthly gross revenue", dollars(r["monthly_targeted_revenue"]))
            st.metric("Monthly operating contribution", dollars(r["monthly_operating_contribution"]))
            st.metric(
                "Additional premium needed per current job", dollars(r["required_additional_premium_per_job"])
            )
            st.dataframe(pd.DataFrame(list(r.items()), columns=["Metric", "Value"]), hide_index=True)
        inputs = dict(
            mapped_acres=acres,
            jobs=jobs,
            customers=customers,
            coverage=coverage,
            conventional=asdict(conventional),
            targeted=asdict(targeted),
            conventional_costs=asdict(cc),
            targeted_costs=asdict(tc),
            subscription=subscription,
        )
        with st.expander("Export this estimate · JSON / CSV"):
            downloads(report("operator", inputs, r), "operator")
        with st.expander("How this estimate works · assumptions and limitations"):
            st.write(
                "Monthly contribution = job revenue − modeled job costs − software subscription (AI-assisted only). Additional monthly contribution compares the two programs. Default job costs include labor, equipment time, energy and travel; they are editable, not removed."
            )
            st.write(LIMITATIONS.replace("partial budget", "cost estimate"))
