"""Pricing, unit economics, data acquisition, reinvestment and privacy boundaries."""

from dataclasses import replace
import json

import pytest

from pestpredict.finance.acquisition import DataStrategy, calculate_acquisition, reinvestment
from pestpredict.finance.saas import Cohort, Plan, SaaSCosts, calculate_saas, seasonal_bill
from pestpredict.financial_admin import example_config, internal_enabled, models, validate_config
from pestpredict.telemetry import measured_inference


def test_subscription_overage_and_hypotheses():
    starter = Plan("Starter", 149, 200, 0.5)
    pro = Plan("Professional", 399, 1000, 0.3)
    assert starter.bill(200)["total"] == 149
    assert starter.bill(320)["total"] == 209
    assert pro.bill(1200)["total"] == 459
    assert seasonal_bill(starter, 320, 6)["total"] == 1254
    assert seasonal_bill(Plan("Quarter", 400, 600, 0.5, 3), 300, 4) == {
        "base": 800,
        "overage": 150,
        "total": 950,
        "billed_periods": 2,
    }
    assert seasonal_bill(starter, 0, 0)["total"] == 0
    with pytest.raises(ValueError, match="Enterprise"):
        Plan("Enterprise", None, 100, 0.2).bill(100)
    with pytest.raises(ValueError, match="Pilot"):
        Plan("Pilot", 0, 25, 0, hard_limit=True).bill(26)
    with pytest.raises(ValueError, match="Pilot"):
        seasonal_bill(Plan("Pilot", 0, 25, 0, hard_limit=True), 20, 2)


def test_saas_example_independent_arithmetic():
    plans, cohorts, costs = models(example_config())
    r = calculate_saas(plans, cohorts, costs)
    # Annual base: 10*149*6 + 5*399*6 = 20910; overage: 5*200*.30*6 = 1800.
    assert r["annual_mapped_acres"] == 48000
    assert r["monthly_recurring_revenue_normalized"] == 1742.5
    assert r["monthly_overage_revenue_normalized"] == 150
    # Annual processing 48000*.07*1.1=3696; storage=1152; transfer=480;
    # support=900; payment=22710*.03+90*.30=708.3. Total=6936.3.
    assert r["monthly_variable_cost"] == pytest.approx(578.025)
    assert r["monthly_gross_profit"] == pytest.approx(1314.475)
    assert r["gross_margin_percent"] == pytest.approx(69.45706737)
    assert r["monthly_fixed_overhead"] == 690
    assert r["monthly_operating_profit"] == pytest.approx(624.475)
    assert r["break_even_operator_count"] == 8
    assert r["revenue_per_mapped_acre"] == pytest.approx(22710 / 48000)
    assert r["average_variable_cost_per_mapped_acre"] == pytest.approx(6936.3 / 48000)


def test_separate_stitching_and_failed_repeat_costs():
    plans = [Plan("P", 100, 1000, 0)]
    cohorts = [Cohort("P", 1, 100, 1, 50)]
    costs = SaaSCosts(
        inference_per_acre=1, repeat_fraction=0.5, stitching_price_per_acre=2, stitching_cost_per_acre=1
    )
    r = calculate_saas(plans, cohorts, costs)
    assert r["annual_raw_stitching_acres"] == 50
    assert r["monthly_revenue"] == pytest.approx(200 / 12)
    assert r["monthly_variable_cost"] == pytest.approx(200 / 12)
    assert r["gross_margin_percent"] == 0
    assert r["break_even_operator_count"] is None


def test_zero_and_negative_gross_margins():
    plan = Plan("Free", 0, 100, 0)
    r = calculate_saas([plan], [Cohort("Free", 1, 50)], SaaSCosts(inference_per_acre=1))
    assert r["gross_margin_percent"] is None
    assert r["monthly_operating_profit"] == -50
    assert r["break_even_operator_count"] is None
    r = calculate_saas(
        [replace(plan, price_per_period=10)], [Cohort("Free", 1, 50)], SaaSCosts(inference_per_acre=1)
    )
    assert r["gross_margin_percent"] == -400
    r = calculate_saas([plan], [], SaaSCosts(hosting_monthly=5))
    assert r["monthly_operating_profit"] == -5
    assert r["revenue_per_mapped_acre"] is None


@pytest.mark.parametrize(
    "plan,months",
    [
        (Plan("P", 1, 1, 1, 0), 1),
        (Plan("P", -1, 1, 1), 1),
        (Plan("P", 1, 1, 1), 13),
        (Plan("P", 1, 1, 1), 1.2),
    ],
)
def test_invalid_subscription(plan, months):
    with pytest.raises(ValueError):
        seasonal_bill(plan, 1, months)


def test_saas_invalid_cohort_or_cost():
    with pytest.raises(ValueError):
        calculate_saas([Plan("P", 1, 1, 1)], [Cohort("Unknown", 1, 1)], SaaSCosts())
    with pytest.raises(ValueError):
        calculate_saas([Plan("P", 1, 1, 1)], [Cohort("P", 1, 1, 1, 2)], SaaSCosts())
    with pytest.raises(ValueError):
        SaaSCosts(inference_per_acre=float("nan")).validate()


def test_data_strategies_drone_budget_and_units():
    config = example_config()
    a = calculate_acquisition(DataStrategy(**config["collect"]))
    b = calculate_acquisition(DataStrategy(**config["license"]))
    assert a["startup_expenditure"] == 7000
    assert a["total"] == 10900
    assert a["cost_per_usable_training_acre"] == 27.25
    assert a["cost_per_independently_labeled_field"] == 1362.5
    assert a["cost_per_labeled_image"] == 13.625
    assert b["total"] == 5500
    assert b["cost_per_usable_training_acre"] == 13.75
    assert not b["rights_prerequisite_met"]
    x = DataStrategy("License", purchase_basis="dataset", purchase_price=100, datasets=5, acres=100)
    assert calculate_acquisition(x)["imagery_purchase_cost"] == 500
    assert (
        calculate_acquisition(replace(x, purchase_basis="flight", flights=2))["imagery_purchase_cost"] == 200
    )
    assert calculate_acquisition(replace(x, usable_fraction=0))["cost_per_labeled_image"] is None
    with pytest.raises(ValueError):
        calculate_acquisition(replace(x, purchase_price=-1))


def test_reserves_cash_not_revenue_and_payback():
    r = reinvestment(1000, -200, 0.4, 0.3, 0.2, 5500, 100, 250)
    assert r["monthly_cash_after_adjustments"] == 800
    assert r["monthly_data_reserve"] == 320
    assert r["months_to_fund_equipment"] == 17
    assert r["equipment_payback_months"] == 22
    loss = reinvestment(-100, 0, 0.4, 0.3, 0.2, 5500)
    assert loss["monthly_data_reserve"] == 0 and loss["months_to_fund_equipment"] is None
    assert loss["equipment_payback_months"] is None
    assert reinvestment(0, 0, 0.4, 0.3, 0.2, 5500, 5500)["months_to_fund_equipment"] == 0
    with pytest.raises(ValueError, match="100%"):
        reinvestment(1, 0, 0.5, 0.4, 0.2, 5500)


def test_configuration_roundtrip_and_bad_inputs():
    config = validate_config(json.loads(json.dumps(example_config())))
    config["plans"][1]["price_per_period"] = 199
    assert validate_config(config)["plans"][1]["price_per_period"] == 199
    config["adoption_scenarios"]["Base"] = -1
    with pytest.raises(ValueError):
        validate_config(config)


def test_internal_explicit_optin_and_hosted_override(monkeypatch):
    monkeypatch.delenv("PESTPREDICT_HOSTED", raising=False)
    monkeypatch.delenv("PESTPREDICT_INTERNAL_FINANCE", raising=False)
    assert not internal_enabled()
    monkeypatch.setenv("PESTPREDICT_INTERNAL_FINANCE", "1")
    assert internal_enabled()
    monkeypatch.setenv("PESTPREDICT_HOSTED", "1")
    assert not internal_enabled()


def test_telemetry_failure_price_unknown_and_private_data_excluded(tmp_path, monkeypatch):
    monkeypatch.delenv("PESTPREDICT_HOSTED", raising=False)
    monkeypatch.setenv("PESTPREDICT_TELEMETRY_DIR", str(tmp_path))
    monkeypatch.delenv("PESTPREDICT_COMPUTE_USD_PER_HOUR", raising=False)

    @measured_inference
    def fail(input_path, output):
        raise ValueError("private exception with field details")

    with pytest.raises(ValueError):
        fail("nonexistent-private-image.tif", tmp_path)
    rows = [json.loads(p.read_text()) for p in tmp_path.glob("*.json")]
    assert len(rows) == 1 and not rows[0]["success"]
    assert rows[0]["estimated_compute_cost"] is None
    assert "private" not in json.dumps(rows)
    assert "coordinates" not in json.dumps(rows)
    monkeypatch.setenv("PESTPREDICT_HOSTED", "1")
    with pytest.raises(ValueError):
        fail("anything", tmp_path)
    assert len(list(tmp_path.glob("*.json"))) == 1


def test_telemetry_success_hourly_cost(tmp_path, monkeypatch):
    monkeypatch.delenv("PESTPREDICT_HOSTED", raising=False)
    monkeypatch.setenv("PESTPREDICT_TELEMETRY_DIR", str(tmp_path))
    monkeypatch.setenv("PESTPREDICT_COMPUTE_USD_PER_HOUR", "2")

    @measured_inference
    def success(input_path, output):
        return {"device": "cpu", "georeferenced": False, "source": "PRIVATE"}

    assert success("missing.tif", tmp_path)["source"] == "PRIVATE"
    record = json.loads(next(tmp_path.glob("*.json")).read_text())
    assert record["success"] and record["resource_type"] == "cpu"
    assert record["estimated_compute_cost"] == pytest.approx(2 * record["duration_seconds"] / 3600)
    assert "PRIVATE" not in json.dumps(record)


def test_valid_mapped_acres_measured_from_nodata_mask(tmp_path):
    import numpy as np
    import rasterio
    from rasterio.transform import from_origin
    from pestpredict.telemetry import valid_imagery_acres
    from pestpredict.finance.common import ACRE_M2

    path = tmp_path / "synthetic-mask.tif"
    # Original synthetic local equal-area fixture: 100 valid 1m² pixels plus nodata.
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=20,
        height=10,
        count=1,
        dtype="uint8",
        crs="EPSG:6933",
        transform=from_origin(0, 10, 1, 1),
        nodata=255,
    ) as dst:
        data = np.full((10, 20), 255, dtype=np.uint8)
        data[:, :10] = 0
        dst.write(data, 1)
    assert valid_imagery_acres(path) == pytest.approx(100 / ACRE_M2, rel=1e-5)
