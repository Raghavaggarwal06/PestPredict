"""Separate opt-in local business simulator. Never reachable from public navigation."""

from dataclasses import asdict, replace
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

from .finance.acquisition import DataStrategy, calculate_acquisition, reinvestment
from .finance.common import nonnegative
from .finance.saas import Cohort, Plan, SaaSCosts, calculate_saas
from .finance.reporting import report
from .financial_ui import dollars, downloads, hero
from .hosting import hosted_mode


def internal_enabled():
    return not hosted_mode() and os.environ.get("PESTPREDICT_INTERNAL_FINANCE") == "1"


def example_config():
    return json.loads((Path(__file__).parent / "finance/business_example.json").read_text())


def models(config):
    plans = [Plan(**p) for p in config["plans"]]
    cohorts = [Cohort(**c) for c in config["cohorts"]]
    costs = SaaSCosts(**config["costs"])
    for plan in plans:
        # Validate custom Enterprise only when selected; null represents no quoted price.
        replace(plan, price_per_period=plan.price_per_period or 0).bill(0)
    return plans, cohorts, costs


def validate_config(config):
    plans, cohorts, costs = models(config)
    calculate_saas(plans, cohorts, costs)
    for key in ("collect", "license"):
        calculate_acquisition(DataStrategy(**config[key]))
    reinvestment(0, **config["reinvestment"])
    nonnegative(**config["adoption_scenarios"])
    return config


def settings_editor(config):
    with st.expander("Load / edit all assumptions · portable JSON configuration"):
        st.caption(
            "All values are editable without code. Actual private configurations stay in this session unless explicitly downloaded. No autosave or public analytics."
        )
        uploaded = st.file_uploader("Load saved business assumptions", type=["json"])
        if uploaded and st.button("Load uploaded assumptions"):
            if uploaded.size > 1024 * 1024:
                st.error("Configuration exceeds 1 MiB")
            else:
                new = validate_config(json.loads(uploaded.getvalue()))
                st.session_state["business_config"] = new
                st.rerun()
        text = st.text_area("Business configuration JSON", json.dumps(config, indent=2), height=350)
        if st.button("Apply edited configuration"):
            st.session_state["business_config"] = validate_config(json.loads(text))
            st.rerun()
        st.download_button(
            "Save current business assumptions",
            json.dumps(config, indent=2),
            "private_business_assumptions.json",
            "application/json",
        )
    return config


def saas_view(config):
    plans, cohorts, costs = models(config)
    st.subheader("Proposed subscription plans")
    st.dataframe(pd.DataFrame([asdict(p) for p in plans]), hide_index=True)
    st.caption(
        "Proposed prices: uploaded orthomosaics. Pilot is a one-time 25-acre evaluation with no production guarantees. Enterprise requires an explicit negotiated price. Use the configuration editor to change prices, included acres, period months and overages."
    )
    st.subheader("Adoption and usage assumptions")
    st.dataframe(pd.DataFrame([asdict(c) for c in cohorts]), hide_index=True)
    st.caption(
        "Usage is mapped acres per operator per active month. Allowances reset per billed period with no rollover; partial final periods are billed in full. Raw-image stitching is an optional separate service on a subset of mapped acres."
    )
    r = calculate_saas(plans, cohorts, costs)
    st.subheader("Annualized seasonal economics · monthly equivalents")
    a, b, c, d = st.columns(4)
    a.metric("Recurring revenue / month", dollars(r["monthly_recurring_revenue_normalized"]))
    b.metric("Usage overage / month", dollars(r["monthly_overage_revenue_normalized"]))
    c.metric(
        "Gross margin",
        f"{r['gross_margin_percent']:.2f}%" if r["gross_margin_percent"] is not None else "Undefined",
    )
    d.metric("Operating profit / loss", dollars(r["monthly_operating_profit"]))
    a, b, c = st.columns(3)
    a.metric("Variable cost / mapped acre", dollars(r["average_variable_cost_per_mapped_acre"]))
    b.metric("Revenue / mapped acre", dollars(r["revenue_per_mapped_acre"]))
    c.metric(
        "Break-even operators",
        r["break_even_operator_count"]
        if r["break_even_operator_count"] is not None
        else "No finite threshold",
    )
    st.caption(
        "These are hypothetical annual totals divided by 12, not observed MRR or a monthly cash forecast. Off-season fixed costs continue. Break-even holds the current plan mix, usage and season length constant."
    )
    st.dataframe(pd.DataFrame(list(r.items()), columns=["Metric", "Value"]), hide_index=True)
    st.subheader("Model cost sensitivity")
    rows = []
    for multiplier in (0, 0.5, 1, 2, 5):
        estimate = calculate_saas(
            plans, cohorts, replace(costs, inference_per_acre=costs.inference_per_acre * multiplier)
        )
        rows.append(
            {
                "Inference cost multiplier": multiplier,
                "Inference $/ac": costs.inference_per_acre * multiplier,
                "Monthly operating profit $": estimate["monthly_operating_profit"],
                "Gross margin %": estimate["gross_margin_percent"],
            }
        )
    st.line_chart(pd.DataFrame(rows).set_index("Inference cost multiplier")[["Monthly operating profit $"]])
    st.dataframe(rows, hide_index=True)
    st.warning(
        "Compute and support defaults are illustrative assumptions, not measured benchmarks. Set costs from real pipeline measurements, invoices and operator interviews. Do not double-count hourly compute and per-acre compute for the same resource."
    )
    with st.expander("Cost assumption ledger"):
        st.json(asdict(costs))
    downloads(report("internal_saas", config, r), "internal_saas")


def acquisition_view(config):
    st.subheader("Data acquisition: collect or license")
    st.warning(
        "Permission, ownership, informed consent and explicit commercial ML training rights are prerequisites. Payment for imagery alone does not grant training rights. Keep executed agreements outside this repository."
    )
    results = {}
    for key, col in zip(("collect", "license"), st.columns(2)):
        with col:
            strategy = DataStrategy(**config[key])
            st.markdown(f"### {strategy.name}")
            st.caption(
                "Editable line items, denominators and usable fractions are in the configuration editor."
            )
            st.json(asdict(strategy), expanded=False)
            r = calculate_acquisition(strategy)
            results[key] = r
            st.metric("Total campaign + startup budget", dollars(r["total"]))
            st.metric("Cost / usable labeled acre", dollars(r["cost_per_usable_training_acre"]))
            st.metric(
                "Cost / independently labeled field", dollars(r["cost_per_independently_labeled_field"])
            )
            st.metric("Cost / labeled image", dollars(r["cost_per_labeled_image"]))
            if not strategy.rights_confirmed:
                st.error(
                    "Rights prerequisites unconfirmed — budget comparison only; acquisition is not authorized."
                )
    delta = results["collect"]["total"] - results["license"]["total"]
    st.write(
        f"Collection minus licensing total: {dollars(delta)}. Compare like-for-like quality and independent fields before choosing."
    )
    st.bar_chart(
        pd.DataFrame(
            {
                "Collect": [
                    results["collect"]["startup_expenditure"],
                    results["collect"]["campaign_operating_cost"]
                    + results["collect"]["imagery_purchase_cost"],
                ],
                "License": [
                    results["license"]["startup_expenditure"],
                    results["license"]["campaign_operating_cost"]
                    + results["license"]["imagery_purchase_cost"],
                ],
            },
            index=["Startup", "Campaign"],
        ).T
    )
    st.caption(
        "The $5,500 drone line is the user-supplied $5,000–$6,000 budget midpoint, not a verified multispectral equipment quote. Usable outputs must be independently labeled and quality checked; repeat images of one field are not independent fields. This comparison charges startup to the first campaign; later campaigns can set startup to zero."
    )
    downloads(
        report("internal_acquisition", {k: config[k] for k in ("collect", "license")}, results),
        "internal_data",
    )


def reinvestment_view(config):
    plans, cohorts, costs = models(config)
    st.subheader("Adoption, reserves and equipment funding")
    st.caption(
        "All adoption scenarios are hypothetical. Counts are rounded down to whole operators. Monthly cash is an annualized planning equivalent; seasonal liquidity needs a dated cash forecast."
    )
    rows = []
    for name, multiplier in config["adoption_scenarios"].items():
        hypothetical = [replace(c, operators=int(c.operators * multiplier)) for c in cohorts]
        financial = calculate_saas(plans, hypothetical, costs)
        cash = reinvestment(financial["monthly_operating_profit"], **config["reinvestment"])
        rows.append(
            {
                "Scenario": name,
                "Operators": sum(c.operators for c in hypothetical),
                "Monthly revenue $": financial["monthly_revenue"],
                "Operating profit $": financial["monthly_operating_profit"],
                **cash,
            }
        )
    st.dataframe(rows, hide_index=True)
    st.bar_chart(
        pd.DataFrame(rows).set_index("Scenario")[
            ["monthly_data_reserve", "monthly_rd_reserve", "monthly_contingency_reserve"]
        ]
    )
    st.json(config["reinvestment"])
    st.caption(
        "Cash adjustments must include taxes, debt service, capital spending, working capital and collection timing as applicable. Reserves use positive cash after those adjustments. Funding months use remaining equipment cost divided by data reserves. Economic payback requires separately entered incremental monthly cash benefit attributable to the equipment; zero means unestablished."
    )
    downloads(report("internal_reinvestment", config, {"scenarios": rows}), "internal_reserves")


def telemetry_view():
    st.subheader("Local inference measurements")
    st.write(
        "Enable local opt-in measurement with PESTPREDICT_TELEMETRY_DIR=.private/inference-costs and set PESTPREDICT_COMPUTE_USD_PER_HOUR to your actual resource quote. Hosted/public analytics never receive telemetry."
    )
    directory = os.environ.get("PESTPREDICT_TELEMETRY_DIR")
    rows = []
    if directory:
        for path in sorted(Path(directory).glob("*.json"))[-1000:]:
            try:
                item = json.loads(path.read_text())
                # Telemetry schema contains scalars only; reject unexpected data.
                allowed = {
                    "schema_version",
                    "job_id",
                    "finished_utc",
                    "width",
                    "height",
                    "valid_mapped_acres",
                    "duration_seconds",
                    "peak_process_rss_bytes",
                    "resource_type",
                    "success",
                    "compute_usd_per_hour",
                    "estimated_compute_cost",
                    "area_status",
                }
                rows.append(
                    {k: v for k, v in item.items() if k in allowed and not isinstance(v, (dict, list))}
                )
            except (ValueError, OSError):
                continue
    if not rows:
        st.info("No measured jobs found. No benchmark is assumed.")
        return
    frame = pd.DataFrame(rows)
    st.dataframe(frame, hide_index=True)
    st.caption(
        "RSS is process lifetime high-water memory, not per-job allocated memory. Valid acreage is imagery support, not a verified field boundary. Failed jobs count toward resource costs. Null area or price means unknown, never zero."
    )
    for month in sorted({str(row.get("finished_utc", ""))[:7] for row in rows}):
        group = [row for row in rows if str(row.get("finished_utc", "")).startswith(month)]
        prices_complete = all(row.get("estimated_compute_cost") is not None for row in group)
        area_complete = all(row.get("valid_mapped_acres") is not None for row in group)
        total = sum(row.get("estimated_compute_cost") or 0 for row in group)
        acres = sum(row.get("valid_mapped_acres") or 0 for row in group)
        st.write(
            {
                "UTC month": month,
                "jobs": len(group),
                "failures": sum(not row.get("success") for row in group),
                "estimated_compute_cost": total if prices_complete else None,
                "measured_mapped_acres": acres if area_complete else None,
                "compute_cost_per_acre": total / acres
                if prices_complete and area_complete and acres
                else None,
            }
        )
    st.download_button(
        "Export local measurement CSV", frame.to_csv(index=False), "private_measurements.csv", "text/csv"
    )


def main():
    st.set_page_config(page_title="PestPredict · Internal Finance", page_icon="🌱", layout="wide")
    if not internal_enabled():
        st.error(
            "Internal finance is disabled. Run the separate local app with PESTPREDICT_INTERNAL_FINANCE=1. Public hosted mode always blocks this app."
        )
        st.stop()
    from .ui import CSS

    st.markdown(CSS, unsafe_allow_html=True)
    hero(
        "INTERNAL / LOCAL BUSINESS SIMULATOR",
        "Build a sustainable service.",
        "Proposed pricing, measured-cost calibration and data investment planning. Illustrative scenarios only.",
    )
    st.warning(
        "Local internal workspace. Bind to 127.0.0.1. This app has no remote-user authentication and must not be deployed publicly; use an authenticated private service for remote access."
    )
    config = st.session_state.setdefault("business_config", example_config())
    try:
        validate_config(config)
        config = settings_editor(config)
        section = st.sidebar.radio(
            "Business workspace",
            ["SaaS & subscriptions", "Inference measurements", "Data acquisition", "Reinvestment"],
        )
        {
            "SaaS & subscriptions": lambda: saas_view(config),
            "Inference measurements": telemetry_view,
            "Data acquisition": lambda: acquisition_view(config),
            "Reinvestment": lambda: reinvestment_view(config),
        }[section]()
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as error:
        st.error(f"Invalid business assumption: {error}")
