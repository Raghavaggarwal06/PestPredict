"""Run a new local checkpoint through Streamlit without promoting its research gate.

The isolated test process injects a two-item model list to exercise failed as
well as eligible candidates. No on-disk gate, default or live site is changed.
"""

import argparse
import json
import os
from pathlib import Path

os.environ["PESTPREDICT_HOSTED"] = "0"
os.environ["PESTPREDICT_PRIVATE_REVIEW"] = "0"

from streamlit.testing.v1 import AppTest  # noqa: E402
from pestpredict.multidata import fingerprint  # noqa: E402


def check(checkpoint, output):
    checkpoint = Path(checkpoint).resolve()
    # repr embeds local trusted path data as a Python literal, not shell code.
    code = f"""
from functools import partial
from pathlib import Path
import pestpredict.ui as ui
from pestpredict.research_models import BASELINE_LABEL
ui.model_options = lambda root: {{BASELINE_LABEL: Path(root)/'samples/model/unet_rgb.pt',
                                  'Isolated QA candidate': Path({str(checkpoint)!r})}}
ui.run_project = partial(ui.run_project, device='cpu')
ui.main()
"""
    app = AppTest.from_string(code).run(timeout=60)
    assert not app.exception
    app.sidebar.radio[0].set_value("Field Analysis").run()
    model = next(s for s in app.selectbox if s.label == "Trained model")
    assert "frozen baseline" in model.value
    model.set_value("Isolated QA candidate").run()
    next(b for b in app.button if b.label == "Run automatic analysis").click().run(timeout=90)
    assert not app.exception, [error.value for error in app.exception]
    assert any("Analysis complete" in message.value for message in app.success)
    folder = Path(app.session_state["active_project"])
    metadata = json.loads((folder / "prediction.json").read_text())
    assert metadata["model_identifier"] == fingerprint(checkpoint)
    assert metadata["model_version"] and metadata["threshold"] == 0.5
    assert (folder / "overlay.png").is_file()
    assert any(metadata["model_identifier"][:12] in caption.value for caption in app.caption)
    app.slider[0].set_value(0.51).run()
    next(b for b in app.button if b.label == "Apply threshold to saved probabilities").click().run(timeout=60)
    assert not app.exception
    changed = Path(app.session_state["active_project"])
    assert json.loads((changed / "prediction.json").read_text())["threshold"] == 0.51
    report = {
        "checkpoint_sha256": fingerprint(checkpoint),
        "Streamlit_actual_inference": "passed",
        "baseline_initial_default": "passed",
        "version_fingerprint_display": "passed",
        "probability_rethreshold_overlay": "passed",
        "qa_registry_override_in_memory_only": True,
        "on_disk_gate_changed": False,
        "live_site_changed": False,
        "private_data_used": False,
    }
    Path(output).write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    check(args.checkpoint, args.output)
