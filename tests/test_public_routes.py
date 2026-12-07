"""Source-route audit must reject downloads, even when HTTP status is 200."""

import importlib.util
import io
from pathlib import Path

import pytest


def load_audit():
    path = Path(__file__).resolve().parents[1] / "scripts/check_public_routes.py"
    spec = importlib.util.spec_from_file_location("route_audit", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Response(io.BytesIO):
    def __init__(self, body, content_type="text/html", code=200):
        super().__init__(body)
        self.headers = {"Content-Type": content_type}
        self.code = code


def test_route_audit_accepts_only_public_shell_and_authorized_destination(monkeypatch):
    module = load_audit()
    monkeypatch.setattr(module, "urlopen", lambda *a, **kw: Response(b"<html>Streamlit public shell</html>"))
    assert len(module.audit("https://pestpredict-team-demo.onrender.com/")) == len(module.PATHS)
    with pytest.raises(ValueError, match="authorized"):
        module.audit("https://unrelated.example/")


@pytest.mark.parametrize(
    "body,kind",
    [
        (b'{"price_per_period":149}', "application/json"),
        (b"from pestpredict.financial_admin import main", "text/plain"),
        (b"<html>streamlit PESTPREDICT_INTERNAL_FINANCE</html>", "text/html"),
    ],
)
def test_route_audit_rejects_source_or_config_without_printing_it(monkeypatch, body, kind):
    module = load_audit()
    monkeypatch.setattr(module, "urlopen", lambda *a, **kw: Response(body, kind))
    with pytest.raises(ValueError, match="Unexpected public response") as error:
        module.audit("https://pestpredict-team-demo.onrender.com/")
    assert body.decode() not in str(error.value)
