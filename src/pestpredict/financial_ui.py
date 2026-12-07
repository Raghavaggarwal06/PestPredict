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
    method = st.radio(
        "Treatment area source",
        ["Manual estimate", "Active PestPredict GIS output", "Upload area summary / GeoJSON"],
        horizontal=True,
    )
    provenance = {"method": "manual estimate"}
    acres = num("Field area (acres)", 320, key="farmer_acres")
    if method == "Manual estimate":
        entry = st.radio("Coverage entry", ["Percentage", "Acres"], horizontal=True)
        if entry == "Percentage":
            coverage = st.slider("Proposed treatment coverage (%)", 0.0, 100.0, 20.0, 0.1) / 100
        else:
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
                "Candidate summary JSON or WGS84 treatment GeoJSON", type=["json", "geojson"]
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
                    "Confirm the imported denominator before calculating. Partial imagery is not whole-field acreage."
                )
                return None
            acres, coverage = provenance["field_acres"], provenance["coverage"]
        st.warning(
            "Imported zones are unvalidated candidates, not verified treatment needs. Review spray width, buffers, exclusions and residual needs."
        )
        st.write(f"Imported scenario: {acres:,.4f} acres · {coverage:.2%} coverage")
        st.json(provenance, expanded=False)
    st.caption(
        f"Area method: {provenance['method']}. Proposed area includes equipment width, buffers and constraints; weed pixel share is never used."
    )
    return acres, coverage, provenance


def chemical_inputs(crop):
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
    for warning in label_warnings(product, crop):
        st.warning(warning)
    if product:
        with st.expander("Sourced product identity and limitations"):
            st.json(product)
    mode = st.radio(
        "Chemical cost entry",
        ["Illustrative expense per acre", "Actual purchase price and product rate"],
        horizontal=True,
    )
    if mode == "Illustrative expense per acre":
        expense = num("Illustrative herbicide expense per treated acre ($)", 20)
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


def farmer_page(root):
    hero(
        "FARMER ECONOMICS / ESTIMATED PARTIAL BUDGET",
        "What could targeted treatment save?",
        "Compare proposed treatment costs with a full-field program. Every assumption stays visible and editable.",
    )
    st.info(
        "Illustrative USD inputs. Estimated costs do not establish realized savings, weed control, crop safety or unchanged yield."
    )
    a, b, c = st.columns(3)
    with a:
        state = st.selectbox("State / location", ["Indiana", "Other/custom"])
        if state == "Other/custom":
            state = st.text_input("Location (optional, avoid farm identifiers)")
    with b:
        crop = st.selectbox("Crop (search by typing)", CROPS)
        if crop == "Other/custom":
            crop = st.text_input("Custom crop")
    with c:
        weed = st.selectbox("Weed species (search by typing)", WEEDS)
        if weed == "Other/custom":
            weed = st.text_input("Custom weed")
    stage = st.text_input("Crop growth stage / tolerant trait (where relevant)")
    application_type = st.selectbox("Application type", ["Post-emergence", "Pre-emergence"])
    if application_type == "Pre-emergence":
        st.warning(
            "Residual/pre-emergence programs may need whole-field coverage; consult the label and agronomist. Use whole-field chemical lines where required."
        )
    try:
        area = coverage_inputs(root)
        if area is None:
            return
        acres, coverage, provenance = area
        st.subheader("Chemical budget")
        chemicals, product, catalog = chemical_inputs(crop)
        a, b, c = st.columns(3)
        with a:
            standard = num("Conventional service ($ / field acre / application)", 15)
        with b:
            target = num("AI-assisted service ($ / billed acre / application)", 18)
        with c:
            basis = st.selectbox("AI-assisted billed acres", ["field", "treated"])
        with st.expander("Advanced costs and risk assumptions"):
            a, b = st.columns(2)
            with a:
                n = st.number_input("Applications per season", 1, 100, 1)
                minimum = num("Minimum AI service charge per application ($)")
                mapping = num("Mapping ($ / field acre / season)")
                scouting = num("Scouting total ($ / season)")
                conventional_other = num("Other conventional costs ($ / season)")
            with b:
                labor = num("Additional AI labor / fuel ($ / season)")
                other = num("Other incremental AI costs ($ / season)")
                rp = st.slider("Probability of an additional treatment (%)", 0, 100, 0) / 100
                rf = st.slider("Field share needing that additional treatment (%)", 0, 100, 0) / 100
                rc = num("All-in additional treatment ($ / re-treated acre)")
                missed = num("Missed-weed loss allowance ($ / field acre / season)")
            st.caption(
                "Re-treatment is one additional seasonal event: probability × field acres × share × all-in cost. No detection accuracy is assumed. Minimum service charges apply to each planned visit, including zero coverage."
            )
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
        st.error(str(error))
        return
    st.divider()
    a, b, c, d = st.columns(4)
    a.metric("Conventional total", dollars(result["conventional_total"]))
    b.metric("AI-assisted total", dollars(result["targeted_total"]))
    c.metric("Estimated savings", dollars(result["savings"]))
    d.metric(
        "Estimated savings (%)",
        f"{result['savings_percent']:.2f}%"
        if result["savings_percent"] is not None
        else "Undefined: $0 baseline",
    )
    if result["savings"] <= 0:
        st.warning("This scenario does not produce positive savings.")
    a, b = st.columns(2)
    be = result["break_even_coverage"]
    a.metric("Break-even treatment coverage", f"{be:.2%}" if be is not None else "No affordable coverage")
    b.metric(
        "Additional fee headroom / field acre / application",
        dollars(result["additional_fee_headroom_per_field_acre_application"]),
    )
    st.caption(
        "At the break-even boundary savings may equal zero; positive savings require a strict improvement. Fee headroom is additional to the entered service invoice; a negative value is the required cost reduction."
    )
    for quantity in result["avoided_quantities"]:
        if quantity["unit"] != "budget acre":
            st.write(
                f"Potential product quantity avoided: {quantity['quantity']:,.4f} {quantity['unit']} · {quantity['name']}"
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
    st.subheader("Cost comparison · USD / season")
    st.bar_chart(breakdown.T, color=["#346748", "#8baf62", "#c6b47a", "#c97b58"])
    st.subheader("Coverage and service-price sensitivity")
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
    downloads(report("farmer", x, result, context), "farmer")
    with st.expander("Formulas, sources and limitations"):
        st.write(LIMITATIONS)
        st.write(
            "Conventional = field acres × applications × (chemical cost/ac + conventional fee/ac) + other costs. Targeted = coverage-adjusted chemicals + service invoices + mapping/operations + expected re-treatment + loss allowance. Savings = conventional − targeted. See docs/FARMER_SAVINGS_CALCULATOR.md for all formulas."
        )
        for source in catalog["sources"]:
            st.markdown(
                f"[{source['title']}]({source['url']}) · reviewed {source['reviewed_on']} · {source['role']}"
            )


def pricing_widgets(prefix, default_rate):
    method = st.selectbox(
        "Pricing method", ["field", "treated", "minimum", "flat", "hybrid"], key=prefix + "method"
    )
    rate = num("Charge ($ / acre)", default_rate, prefix + "rate")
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
    hero(
        "OPERATOR ECONOMICS / MONTHLY PARTIAL BUDGET",
        "Does precision service pay?",
        "Compare service revenue and variable costs, then deduct the software subscription once per month.",
    )
    st.info(
        "All defaults are illustrative. Equal-sized jobs are assumed; customers may have multiple jobs. Contribution excludes unentered fixed ownership costs, tax and financing."
    )
    a, b, c = st.columns(3)
    with a:
        acres = num("Monthly mapped field acres", 3200, "op_acres")
    with b:
        jobs = st.number_input("Monthly jobs", 0, 100000, 10)
        customers = st.number_input("Customer farms", 0, 100000, 10)
    with c:
        coverage = st.slider("Actual treated share of mapped acreage (%)", 0, 100, 20) / 100
        subscription = num("Monthly software subscription + overage ($)", 399, "op_subscription")
    st.caption(
        f"Mapped acres: {acres:,.2f} · actual treated acres: {acres * coverage:,.2f}. Billing method determines billed acres; mapped and treated acres remain separate."
    )
    a, b = st.columns(2)
    with a:
        st.subheader("Conventional service")
        conventional = pricing_widgets("op_c_", 15)
        with st.expander("Conventional variable costs", expanded=True):
            cc = costs_widgets("op_cc_")
    with b:
        st.subheader("AI-assisted service")
        targeted = pricing_widgets("op_t_", 18)
        with st.expander("Targeted-service variable costs", expanded=True):
            tc = costs_widgets("op_tc_")
    try:
        r = calculate_operator(acres, jobs, coverage, conventional, targeted, cc, tc, subscription)
    except ValueError as error:
        st.error(str(error))
        return
    a, b, c = st.columns(3)
    a.metric("AI-assisted monthly gross revenue", dollars(r["monthly_targeted_revenue"]))
    b.metric("Monthly operating contribution", dollars(r["monthly_operating_contribution"]))
    c.metric("More / less than conventional", dollars(r["incremental_profitability"]))
    st.write(
        "AI-assisted service produces greater monthly contribution."
        if r["incremental_profitability"] > 0
        else "AI-assisted service does not produce greater monthly contribution under these assumptions."
    )
    st.metric(
        "Jobs required for positive incremental contribution",
        r["minimum_jobs_for_incremental_profit"] or "No finite threshold at this job margin",
    )
    st.metric("Additional premium needed per current job", dollars(r["required_additional_premium_per_job"]))
    st.caption(
        "Job threshold holds entered average job size and unit costs constant while scaling workload. It does not represent unique customer count. At zero jobs, subscription is still an expense."
    )
    if jobs:
        comparison = pd.DataFrame(
            {
                "Conventional": [
                    r["monthly_conventional_revenue"],
                    r["monthly_conventional_variable_costs"],
                    r["monthly_conventional_contribution"],
                ],
                "AI-assisted": [
                    r["monthly_targeted_revenue"],
                    r["monthly_targeted_variable_costs"],
                    r["monthly_operating_contribution"],
                ],
            },
            index=["Gross revenue", "Variable costs", "Contribution after software"],
        )
        st.bar_chart(comparison, stack=False, color=["#9bad80", "#265d42"])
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
    downloads(report("operator", inputs, r), "operator")
