"""Exercise the hosted UI using only public data and report process peak RSS."""

import json
import os
from pathlib import Path
import resource
import sys

os.environ["PESTPREDICT_HOSTED"] = "1"
os.environ["PESTPREDICT_PRIVATE_REVIEW"] = "1"  # Entry must still refuse private review.

from streamlit.testing.v1 import AppTest  # noqa: E402


def click(app, label):
    next(button for button in app.button if button.label == label).click().run(timeout=90)
    assert not app.exception, [error.value for error in app.exception]


def main():
    root = Path(__file__).resolve().parents[1]
    app = AppTest.from_file(str(root / "app/hosted_app.py")).run(timeout=60)
    assert not app.exception
    assert "Dhyan Field Demo" not in app.sidebar.radio[0].options
    app.sidebar.radio[0].set_value("Field Analysis").run(timeout=30)
    click(app, "Run automatic analysis")
    assert any("Analysis complete" in success.value for success in app.success)
    app.slider[0].set_value(0.51).run(timeout=30)
    click(app, "Apply threshold to saved probabilities")
    folder = Path(app.session_state["active_project"])
    assert json.loads((folder / "prediction.json").read_text())["threshold"] == 0.51
    app.sidebar.radio[0].set_value("Dashboard").run(timeout=30)
    click(app, "Open synthetic field")
    click(app, "Refine candidate treatment zones")
    next(r for r in app.radio if r.label == "GIS input").set_value(
        "Synthetic reference mask (GIS test only)"
    ).run(timeout=30)
    click(app, "Generate reviewable zones")
    zones = json.loads(Path(app.session_state["zones_path"]).read_text())
    assert len(zones["features"]) == 4
    app.sidebar.radio[0].set_value("Farmer Savings").run(timeout=30)
    assert any(m.label == "Your estimated savings" and m.value == "$4,160.00" for m in app.metric)
    fee = next(
        i for i in app.number_input if i.label == "AI-assisted service ($ / billed acre / application)"
    )
    fee.set_value(40).run()
    assert any(m.label == "Your estimated savings" and m.value == "$-2,880.00" for m in app.metric)
    next(r for r in app.radio if r.label == "Treatment area source").set_value(
        "Active PestPredict GIS output"
    ).run()
    next(c for c in app.checkbox if "eligible mapped area" in c.label).check().run()
    assert not app.exception and app.metric
    app.sidebar.radio[0].set_value("Operator Economics").run(timeout=30)
    assert any(m.label == "Additional monthly contribution" and m.value == "$9,201.00" for m in app.metric)
    click(app, "Clear my session files")
    assert not folder.exists()
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    mib = peak / (1024 * 1024 if sys.platform == "darwin" else 1024)
    print(
        json.dumps(
            {
                "hosted_ui": "passed",
                "private_view_blocked": True,
                "financial_calculators": "passed",
                "gis_area_import": "passed",
                "peak_process_mib": round(mib, 1),
            }
        )
    )


if __name__ == "__main__":
    main()
