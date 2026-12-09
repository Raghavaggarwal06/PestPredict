import hashlib
import json

from pestpredict.research_models import BASELINE_LABEL, model_options


def test_research_selector_preserves_baseline_and_blocks_hosted_models(tmp_path):
    directory = tmp_path / "research/multidata"
    directory.mkdir(parents=True)
    checkpoint = tmp_path / "results/multidata_C2_v1/best.pt"
    checkpoint.parent.mkdir(parents=True)
    checkpoint.write_bytes(b"trusted unit fixture, not a serialized model")
    info = {
        "numerical_candidate_gate": True,
        "checkpoint": {
            "sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
            "path": "an-untrusted-manifest-path-is-not-used",
        },
    }
    report = {"models": {"C2": info}}
    path = directory / "comparison.json"
    path.write_text(json.dumps(report))
    options = model_options(tmp_path, hosted=False)
    assert list(options)[0] == BASELINE_LABEL and len(options) == 2
    assert list(options.values())[1] == checkpoint
    assert list(model_options(tmp_path, hosted=True)) == [BASELINE_LABEL]
    checkpoint.write_bytes(b"changed")
    assert list(model_options(tmp_path, hosted=False)) == [BASELINE_LABEL]


def test_failed_generalization_gate_is_not_offered(tmp_path):
    directory = tmp_path / "research/multidata"
    directory.mkdir(parents=True)
    (directory / "comparison.json").write_text(
        json.dumps({"models": {"B": {"numerical_candidate_gate": False}}})
    )
    assert list(model_options(tmp_path, hosted=False)) == [BASELINE_LABEL]
