"""Financial invariants and independently calculated worked examples."""

from dataclasses import replace
import math

import pytest

from pestpredict.finance.catalog import label_warnings, load_catalog
from pestpredict.finance.common import ACRE_M2, convert
from pestpredict.finance.coverage import from_summary, geojson_acres
from pestpredict.finance.farmer import Chemical, FarmerInputs, calculate_farmer, sensitivity
from pestpredict.finance.operator import JobCosts, Pricing, calculate_operator
from pestpredict.finance.reporting import csv_report, report


@pytest.fixture
def farmer():
    return FarmerInputs(320, 0.2, (Chemical("Illustrative", 20, "budget acre", 1, "budget acre"),))


def test_exact_farmer_example(farmer):
    r = calculate_farmer(farmer)
    assert r["conventional_total"] == 11200
    assert r["targeted_total"] == 7040
    assert r["savings"] == 4160
    assert r["savings_percent"] == pytest.approx(37.142857142857)
    assert r["break_even_coverage"] == pytest.approx(0.85)
    assert r["additional_fee_headroom_per_field_acre_application"] == 13
    assert r["maximum_total_targeted_service"] == 9920


def test_zero_full_and_negative_savings(farmer):
    assert calculate_farmer(replace(farmer, coverage=0))["targeted_total"] == 5760
    full = calculate_farmer(replace(farmer, coverage=1))
    assert full["savings"] == -960
    assert full["avoided_quantities"][0]["quantity"] == 0
    assert calculate_farmer(replace(farmer, targeted_fee=100))["break_even_coverage"] is None


def test_units_and_unit_changes():
    assert convert(128, "US fl oz", "US gal") == 1
    assert convert(1, "US gal", "L") == pytest.approx(3.785411784)
    assert convert(16, "oz wt", "lb") == 1
    a = Chemical("Actual user input", 40, "US gal", 32, "US fl oz")
    assert a.cost_per_acre() == 10
    assert replace(a, rate=0.25, rate_unit="US gal").cost_per_acre() == 10
    with pytest.raises(ValueError, match="Incompatible"):
        replace(a, rate_unit="lb").cost_per_acre()


def test_missing_price_is_not_free(farmer):
    with pytest.raises(ValueError, match="missing"):
        calculate_farmer(replace(farmer, chemicals=(Chemical("Unknown", None, "L", 1, "L"),)))


def test_multiple_chemicals_residual_and_quantity(farmer):
    chemicals = (
        Chemical("Selective", 40, "US gal", 32, "US fl oz"),
        Chemical("Residual", 10, "lb", 1, "lb", True),
    )
    r = calculate_farmer(replace(farmer, chemicals=chemicals))
    assert r["targeted_chemical"] == 3840
    assert r["avoided_quantities"][0]["quantity"] == 8192  # US fl oz
    assert r["avoided_quantities"][1]["quantity"] == 0


def test_minimum_applications_risk_and_mapping(farmer):
    x = replace(
        farmer,
        applications=2,
        targeted_basis="treated",
        targeted_fee=1,
        minimum_job_fee=500,
        mapping_per_acre=2,
        scouting_total=100,
        additional_labor_fuel=50,
        other_incremental=25,
        retreat_probability=0.5,
        retreat_fraction=0.1,
        retreat_cost_per_acre=30,
        missed_weed_loss_per_field_acre=1,
    )
    r = calculate_farmer(x)
    assert r["targeted_total"] == 2560 + 1000 + 640 + 100 + 50 + 25 + 480 + 320
    threshold = r["break_even_coverage"]
    assert threshold == 1
    assert calculate_farmer(replace(x, coverage=threshold))["savings"] > 0
    y = replace(x, targeted_fee=15)
    threshold = calculate_farmer(y)["break_even_coverage"]
    assert calculate_farmer(replace(y, coverage=threshold))["savings"] == pytest.approx(0, abs=1e-8)


def test_break_even_degenerate_cases(farmer):
    x = replace(farmer, chemicals=(Chemical("free", 0, "L", 0, "L"),), conventional_fee=0, targeted_fee=0)
    r = calculate_farmer(x)
    assert r["savings_percent"] is None
    assert r["break_even_coverage"] == 1
    assert calculate_farmer(replace(x, minimum_job_fee=1))["break_even_coverage"] is None


@pytest.mark.parametrize(
    "change",
    [
        {"acres": 0},
        {"coverage": 1.1},
        {"coverage": -0.1},
        {"applications": 1.5},
        {"targeted_fee": math.nan},
        {"targeted_fee": math.inf},
        {"retreat_probability": 2},
        {"targeted_basis": "weed pixels"},
    ],
)
def test_invalid_farmer_inputs(farmer, change):
    with pytest.raises(ValueError):
        calculate_farmer(replace(farmer, **change))


def test_sensitivity_consistency(farmer):
    rows = sensitivity(farmer, coverages=(0, 0.2, 1), fee_multipliers=(1,))
    assert rows[1]["savings"] == 4160
    assert rows[0]["savings"] > rows[1]["savings"] > rows[2]["savings"]


@pytest.mark.parametrize(
    "method,expected",
    [("field", 5760), ("treated", 1152), ("minimum", 500), ("flat", 1000), ("hybrid", 6760)],
)
def test_operator_pricing(method, expected):
    assert Pricing(method, 18, 1000, 500).revenue(320, 64) == expected
    assert Pricing(method, 18, 1000, 500, 100).revenue(320, 64) == expected + 100


def test_operator_example_and_threshold():
    costs = JobCosts(
        flight_hours=2,
        other_labor_hours=1,
        labor_per_hour=25,
        equipment_per_flight_hour=20,
        energy_per_job=10,
        travel_per_job=30,
    )
    r = calculate_operator(3200, 10, 0.2, Pricing(per_acre=15), Pricing(), costs, costs, 399)
    assert r["conventional_variable_cost_per_job"] == 155
    assert r["monthly_targeted_revenue"] == 57600
    assert r["monthly_operating_contribution"] == 55651
    assert r["incremental_profitability"] == 9201
    assert r["minimum_jobs_for_incremental_profit"] == 1
    assert r["required_additional_premium_per_job"] == 0
    # At identical service margins subscription makes targeted less profitable.
    r = calculate_operator(3200, 10, 0.2, Pricing(), Pricing(), costs, costs, 399)
    assert r["minimum_jobs_for_incremental_profit"] is None
    assert r["incremental_profitability"] == -399
    assert r["required_additional_premium_per_job"] == 39.9
    assert (
        calculate_operator(0, 0, 0, Pricing(), Pricing(), costs, costs, 399)["monthly_operating_contribution"]
        == -399
    )
    with pytest.raises(ValueError):
        calculate_operator(100, 0, 0.2, Pricing(), Pricing(), costs, costs)


def test_summary_area_import_rejects_pixel_metadata():
    with pytest.raises(ValueError):
        from_summary({"flagged_pixel_share": 0.2})
    r = from_summary(
        {
            "candidate_area_m2": 64 * ACRE_M2,
            "valid_eligible_field_area_m2": 320 * ACRE_M2,
            "area_method": "equal area",
            "source": "private path",
            "coordinates": [1, 2],
        }
    )
    assert r["coverage"] == pytest.approx(0.2)
    assert "source" not in r["metadata"] and "coordinates" not in r["metadata"]
    with pytest.raises(ValueError):
        from_summary({"candidate_area_m2": 3, "valid_eligible_field_area_m2": 2, "area_method": "x"})


def test_geojson_union_and_holes():
    from pyproj import Geod

    ring = [[0, 0], [0.001, 0], [0.001, 0.001], [0, 0.001], [0, 0]]
    feature = {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [ring]}}
    one = geojson_acres(feature)
    expected = abs(Geod(ellps="WGS84").polygon_area_perimeter(*zip(*ring))[0]) / ACRE_M2
    assert one == pytest.approx(expected, rel=1e-6)
    assert geojson_acres({"type": "FeatureCollection", "features": [feature, feature]}) == pytest.approx(one)
    hole = [[0.0002, 0.0002], [0.0008, 0.0002], [0.0008, 0.0008], [0.0002, 0.0008], [0.0002, 0.0002]]
    assert (
        geojson_acres({"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [ring, hole]}}) < one
    )
    assert geojson_acres({"type": "FeatureCollection", "features": []}) == 0
    with pytest.raises(ValueError):
        geojson_acres({"crs": "EPSG:3857"})


def test_catalog_never_claims_label_approval():
    p = load_catalog()["products"][0]
    assert p["price"] is None and not p["current_indiana_label_verified"]
    assert any("NOT established" in w for w in label_warnings(p, "Corn"))
    assert any("no sourced" in w for w in label_warnings(p, "Unknown crop"))
    assert any("Custom/unverified" in w for w in label_warnings(None, "Soybeans"))


def test_export_has_assumptions_and_formula_safe_cells(farmer):
    r = report("farmer", farmer, calculate_farmer(farmer), {"note": "=external()"})
    csv = csv_report(r)
    assert "inputs.chemicals[0].price,20" in csv and "'=external()" in csv
    assert "limitations" in csv


@pytest.mark.parametrize(
    "data",
    [
        None,
        [],
        {"type": "FeatureCollection", "features": {}},
        {"type": "FeatureCollection", "features": [None]},
        {"type": "Feature", "geometry": None},
        {"type": "Feature", "geometry": {"type": "unknown"}},
    ],
)
def test_malformed_geojson_rejected(data):
    with pytest.raises(ValueError):
        geojson_acres(data)


def test_catalog_file_missing_is_explicit(monkeypatch):
    from unittest.mock import patch
    from pestpredict.finance.catalog import load_catalog

    with patch("pestpredict.finance.catalog.Path.read_text", side_effect=FileNotFoundError):
        assert load_catalog() == {"products": [], "sources": [], "unavailable": True}
