"""Audit tracked/staged publication paths; never scans the private collection."""

from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DENIED_PARTS = {".private", ".venv", ".aws", "__pycache__", ".pytest_cache", ".ruff_cache"}
TEXT_SUFFIXES = {".py", ".md", ".json", ".toml", ".txt", ".yaml", ".yml", ".csv", ".html", ".gitignore"}


def audit(paths):
    errors = []
    private_markers = set()
    local_manifest = ROOT / ".private/dhyan_demo/selection.json"
    if local_manifest.is_file():
        private_source = Path(json.loads(local_manifest.read_text())["source"])
        private_markers = {private_source.parents[1].name, private_source.parents[3].name}
    for relative in paths:
        path = ROOT / relative
        parts = Path(relative).parts
        if any(p in DENIED_PARTS for p in parts) or relative.startswith(
            ("data/raw/", "data/processed/", "data/fields/")
        ):
            errors.append(f"{relative}: private/cache/raw path")
        if path.is_symlink():
            errors.append(f"{relative}: symlink not allowed in publication set")
        if not path.is_file():
            continue
        if path.stat().st_size > 5 * 1024 * 1024:
            errors.append(f"{relative}: file exceeds 5 MiB public-asset budget")
        if path.suffix in (".pt", ".pth") and relative != "samples/model/unet_rgb.pt":
            errors.append(f"{relative}: uncurated checkpoint")
        if path.suffix.lower() in TEXT_SUFFIXES or path.name == ".gitignore":
            text = path.read_text(errors="replace")
            # Host paths, original private identifiers and recognizable secret forms.
            # Web source paths are not local home directories.
            # Only this host-path check excludes URLs; secret/private-marker
            # checks below still inspect the complete original text.
            host_path_text = re.sub(r"https?://[^\s<>\"')]+", "", text)
            if re.search(r"/(?:Users|home)/[A-Za-z0-9_.-]+/", host_path_text):
                errors.append(f"{relative}: personal absolute path")
            if any(marker in text for marker in private_markers if len(marker) > 5):
                errors.append(f"{relative}: private source identifier")
            if re.search(
                r"gh[pousr]_[A-Za-z0-9]{25,}|AKIA[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----", text
            ):
                errors.append(f"{relative}: possible credential")
    manifest_path = ROOT / "samples/manifest.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text())
        for relative in paths:
            if relative.startswith("samples/") and Path(relative).suffix.lower() in {
                ".png",
                ".tif",
                ".npy",
                ".pt",
                ".geojson",
            }:
                expected = manifest.get(relative)
                if not expected or hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() != expected:
                    errors.append(f"{relative}: missing or mismatched curated public asset fingerprint")
    return errors


if __name__ == "__main__":
    result = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True)
    paths = [p for p in result.stdout.decode().split("\0") if p]
    if not paths:
        print("No tracked/staged files; stage the reviewed publication set before checking.", file=sys.stderr)
        sys.exit(1)
    errors = audit(paths)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(1)
    print(f"Publication path/content audit passed for {len(paths)} tracked/staged files.")
