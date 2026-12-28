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


def test_web_source_paths_are_not_local_homes_but_secrets_still_reject(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "publication_check", root / "scripts/check_public_assets.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    document = tmp_path / "sources.md"
    url = "https://ag.purdue.edu/commercialag/home/wp-content/uploads/example.pdf"
    document.write_text(f"[Source]({url})")
    assert not module.audit(["sources.md"])
    for home_kind in ("Users", "home"):
        document.write_text("/" + home_kind + "/example/private/image.tif")
        assert any("personal absolute path" in e for e in module.audit(["sources.md"]))
    document.write_text(url + "?token=" + "ghp_" + "x" * 30)
    assert any("possible credential" in e for e in module.audit(["sources.md"]))
