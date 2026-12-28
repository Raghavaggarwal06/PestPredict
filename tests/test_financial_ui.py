"""Run real Streamlit scripts, edit inputs, check results and access boundaries."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def input_label(app, label):
    return next(x for x in app.number_input if x.label == label)


def test_public_farmer_and_operator_workflows(monkeypatch):
    monkeypatch.setenv("PESTPREDICT_HOSTED", "1")
    app = AppTest.from_file(str(ROOT / "app/hosted_app.py")).run(timeout=30)
    assert not app.exception
    assert all("Internal" not in name and "SaaS" not in name for name in app.sidebar.radio[0].options)
    app.sidebar.radio[0].set_value("Farmer Savings").run(timeout=30)
    assert not app.exception, [e.message for e in app.exception]
    assert any(m.label == "Your estimated savings" and m.value == "$4,160.00" for m in app.metric)
    input_label(app, "AI-assisted service ($ / billed acre / application)").set_value(40).run(timeout=30)
    assert not app.exception
    assert any(m.label == "Your estimated savings" and m.value == "$-2,880.00" for m in app.metric)
    next(r for r in app.radio if r.label == "Chemical cost entry").set_value(
        "Actual purchase price and product rate"
    ).run()
    assert not app.exception
    assert any("missing is not zero" in e.value for e in app.error)
    input_label(app, "Actual purchase price per unit ($)").set_value(80)
    input_label(app, "Actual product rate per treated acre (label / agronomist)").set_value(32).run()
    assert not app.exception
    assert not app.error
    app.sidebar.radio[0].set_value("Operator Economics").run(timeout=30)
    assert not app.exception
    assert any(m.label == "Additional monthly contribution" and m.value == "$9,201.00" for m in app.metric)
    app.selectbox(key="op_t_method").set_value("treated").run()
    assert not app.exception
    assert any("does not produce greater" in m.value for m in app.markdown)


def test_internal_disabled_and_hosted_always_blocks(monkeypatch):
    monkeypatch.setenv("PESTPREDICT_HOSTED", "0")
    monkeypatch.delenv("PESTPREDICT_INTERNAL_FINANCE", raising=False)
    app = AppTest.from_file(str(ROOT / "app/internal_finance.py")).run()
    assert not app.exception and app.error
    assert not app.get("download_button")
    monkeypatch.setenv("PESTPREDICT_INTERNAL_FINANCE", "1")
    monkeypatch.setenv("PESTPREDICT_HOSTED", "1")
    app = AppTest.from_file(str(ROOT / "app/internal_finance.py")).run()
    assert app.error and not app.get("download_button")


def test_internal_pages_and_invalid_configuration(monkeypatch):
    monkeypatch.setenv("PESTPREDICT_HOSTED", "0")
    monkeypatch.setenv("PESTPREDICT_INTERNAL_FINANCE", "1")
    app = AppTest.from_file(str(ROOT / "app/internal_finance.py")).run(timeout=30)
    assert not app.exception
    assert any(m.label == "Operating profit / loss" and m.value == "$624.48" for m in app.metric)
    for page in ["Data acquisition", "Reinvestment", "Inference measurements"]:
        app.sidebar.radio[0].set_value(page).run(timeout=30)
        assert not app.exception, [e.message for e in app.exception]
    app.text_area[0].set_value('{"invalid": true}')
    next(b for b in app.button if b.label == "Apply edited configuration").click().run()
    assert not app.exception and app.error


def test_farmer_uses_saved_candidate_area_not_pixels(monkeypatch):
    import json
    from pestpredict.finance.common import ACRE_M2

    monkeypatch.setenv("PESTPREDICT_HOSTED", "0")
    app = AppTest.from_file(str(ROOT / "app/streamlit_app.py")).run(timeout=30)
    folder = ROOT / "samples/predictions/synthetic-field"
    app.session_state["active_project"] = str(folder)
    app.sidebar.radio[0].set_value("Farmer Savings").run()
    next(r for r in app.radio if r.label == "Treatment area source").set_value(
        "Active PestPredict GIS output"
    ).run()
    assert not app.exception
    assert not app.metric  # Explicit denominator confirmation required.
    next(c for c in app.checkbox if "eligible mapped area" in c.label).check().run()
    assert not app.exception and app.metric
    summary = json.loads((folder / "candidate_zones.summary.json").read_text())
    actual = next(m.value for m in app.metric if m.label == "Conventional total")
    expected = summary["valid_eligible_field_area_m2"] / ACRE_M2 * 35
    # Small synthetic acreage displays cents, independently checked against GIS denominator.
    from pestpredict.financial_ui import dollars

    assert actual == dollars(expected)


def test_admin_configuration_edits_change_calculated_result(monkeypatch):
    import json

    monkeypatch.setenv("PESTPREDICT_HOSTED", "0")
    monkeypatch.setenv("PESTPREDICT_INTERNAL_FINANCE", "1")
    app = AppTest.from_file(str(ROOT / "app/internal_finance.py")).run()
    config = json.loads(app.text_area[0].value)
    config["costs"]["fixed_overhead_monthly"] += 100
    app.text_area[0].set_value(json.dumps(config))
    next(b for b in app.button if b.label == "Apply edited configuration").click().run()
    assert not app.exception
    assert any(m.label == "Operating profit / loss" and m.value == "$524.48" for m in app.metric)


def test_optional_product_catalog_can_be_unavailable(monkeypatch):
    monkeypatch.setenv("PESTPREDICT_HOSTED", "1")
    monkeypatch.setattr(
        "pestpredict.financial_ui.load_catalog", lambda: {"products": [], "sources": [], "unavailable": True}
    )
    app = AppTest.from_file(str(ROOT / "app/hosted_app.py")).run()
    app.sidebar.radio[0].set_value("Farmer Savings").run()
    assert not app.exception
    assert any("optional sourced product catalog" in info.value for info in app.info)
    assert any(m.label == "Your estimated savings" and m.value == "$4,160.00" for m in app.metric)


def test_redesigned_farmer_preserves_whole_field_and_advanced_costs(monkeypatch):
    monkeypatch.setenv("PESTPREDICT_HOSTED", "0")
    app = AppTest.from_file(str(ROOT / "app/hosted_app.py")).run()
    app.sidebar.radio[0].set_value("Farmer Savings").run()
    values = {m.label: m.value for m in app.metric}
    assert values["Conventional total"] == "$11,200.00"
    assert values["AI-assisted total"] == "$7,040.00"
    assert values["Herbicide expenditure avoided"] == "$5,120.00"
    assert values["Proposed treatment acres / application"] == "64.00"
    assert values["Break-even treatment coverage"] == "85.00%"
    assert any("37.14% savings" in item.value for item in app.markdown)
    next(c for c in app.checkbox if c.label.startswith("Keep this chemical")).check().run()
    assert not app.exception
    values = {m.label: m.value for m in app.metric}
    assert values["Herbicide expenditure avoided"] == "$0.00"
    assert values["Your estimated savings"] == "$-960.00"
    input_label(app, "Mapping ($ / field acre / season)").set_value(2).run()
    assert not app.exception
    assert next(m.value for m in app.metric if m.label == "Your estimated savings") == "$-1,600.00"


def test_operator_preserves_costs_subscription_and_zero_job_case(monkeypatch):
    monkeypatch.setenv("PESTPREDICT_HOSTED", "0")
    app = AppTest.from_file(str(ROOT / "app/hosted_app.py")).run()
    app.sidebar.radio[0].set_value("Operator Economics").run()
    values = {m.label: m.value for m in app.metric}
    assert values["Additional monthly revenue"] == "$9,600.00"
    assert values["Additional monthly contribution"] == "$9,201.00"
    assert values["Break-even jobs · first positive monthly gain"] == "1"
    app.number_input(key="op_tc_travel_per_job").set_value(55).run()
    assert not app.exception
    assert next(m.value for m in app.metric if m.label == "Additional monthly contribution") == "$8,951.00"
    app.number_input(key="op_subscription").set_value(1059).run()
    assert next(m.value for m in app.metric if m.label == "Additional monthly contribution") == "$8,291.00"
    input_label(app, "Monthly jobs").set_value(0)
    app.number_input(key="op_acres").set_value(0).run()
    assert not app.exception and not app.error
    assert next(m.value for m in app.metric if m.label == "Additional monthly contribution") == "$-1,059.00"
    assert next(m.value for m in app.metric if m.label == "Additional monthly revenue") == "$0.00"
