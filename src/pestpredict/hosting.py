"""Small-server execution policy; local ML/GIS defaults remain unchanged."""

from contextlib import contextmanager
from functools import wraps
import os
import re
from pathlib import Path
import tempfile
from threading import Lock
import uuid

HOSTED_UPLOAD_BYTES = 20 * 1024 * 1024
HOSTED_MAX_PIXELS = 600 * 600
HOSTED_MAX_COMPONENTS = 5000
_JOB_LOCK = Lock()


def hosted_mode():
    return os.environ.get("PESTPREDICT_HOSTED") == "1"


def public_build_revision():
    """Only Render's public Git revision, never environment/configuration contents."""
    revision = os.environ.get("RENDER_GIT_COMMIT", "")
    return revision[:12] if hosted_mode() and re.fullmatch(r"[0-9a-f]{40}", revision) else None


def output_directory(state, repository):
    """Hosted sessions own separate temporary folders, never a shared run list."""
    if hosted_mode():
        if "_hosted_workspace" not in state:
            state["_hosted_workspace"] = tempfile.TemporaryDirectory(prefix="pestpredict-session-")
        parent = Path(state["_hosted_workspace"].name)
    else:
        parent = Path(repository) / "results/demo"
    return parent / uuid.uuid4().hex


def clear_session(state):
    workspace = state.pop("_hosted_workspace", None)
    if workspace:
        workspace.cleanup()
    for key in ("active_project", "active_item", "zones_path", "zones_project"):
        state.pop(key, None)


@contextmanager
def analysis_slot():
    """Avoid simultaneous CPU/model/GIS peaks on a single small free instance."""
    if not hosted_mode():
        yield
        return
    if not _JOB_LOCK.acquire(blocking=False):
        raise ValueError("The free server is analyzing another image. Please try again in a moment.")
    try:
        yield
    finally:
        _JOB_LOCK.release()


def hosted_job(function):
    @wraps(function)
    def run(*args, **kwargs):
        with analysis_slot():
            return function(*args, **kwargs)

    return run
