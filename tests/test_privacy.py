import importlib.util
from pathlib import Path


def test_publication_checker_rejects_private_and_raw_paths():
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "publication_check", root / "scripts/check_public_assets.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.audit([".private/never-publish.png", "data/raw/farm.tif"])
    assert not module.audit(["samples/catalog.json", "LICENSE_STATUS.md"])
