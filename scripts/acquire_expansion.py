"""Acquire bounded official public research subsets; no collaborator files/uploads.

Existing complete archives are verified and reused. Interrupted downloads resume
only when the server honors their exact range. New weights remain ignored.
"""

from __future__ import annotations
import argparse
import hashlib
import json
import shutil
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pestpredict.expansion_data import selected_phenobench
from acquire_multidata import extract

SOURCES = {
    "phenobench": dict(
        url="https://www.phenobench.org/data/PhenoBench-v110.zip",
        file="PhenoBench-v110.zip",
        size=7630658167,
        algorithm="md5",
        digest="5168bba762053725890478432cdbdb1d",
        publisher_checksum=True,
    ),
    "lcas_carrots": dict(
        url="https://lcas.lincoln.ac.uk/owncloud/index.php/s/RYni5xngnEZEFkR/download",
        file="LCAS-Carrots2017.zip",
        size=272259428,
        algorithm="sha256",
        digest="717a7b585539f609b7b4a0722f2ea211935427167668be690297dda95793a99a",
        publisher_checksum=False,
    ),
    "lcas_onions": dict(
        url="https://lcas.lincoln.ac.uk/owncloud/index.php/s/e8uiyrogObAPtcN/download",
        file="LCAS-Onions2017.zip",
        size=313597467,
        algorithm="sha256",
        digest="285fdaada66b8c57475452082d02685c2e818536b8bca7d76f195d35f72cd8c5",
        publisher_checksum=False,
    ),
    "resnet18": dict(
        url="https://download.pytorch.org/models/resnet18-f37072fd.pth",
        file="resnet18-f37072fd.pth",
        size=46830571,
        algorithm="sha256",
        digest="f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec",
        publisher_checksum="official_filename_prefix_f37072fd",
    ),
}


def acquire(source):
    cfg = SOURCES[source]
    root = Path("data/raw")
    root.mkdir(exist_ok=True, parents=True)
    path = root / cfg["file"]
    start = time.monotonic()
    if shutil.disk_usage(root).free < cfg["size"] * 3:
        raise OSError("Insufficient disk budget")
    offset = path.stat().st_size if path.exists() else 0
    if offset > cfg["size"]:
        raise ValueError("Existing archive exceeds known size")
    if offset < cfg["size"]:
        req = urllib.request.Request(cfg["url"], headers={"Range": f"bytes={offset}-"} if offset else {})
        with urllib.request.urlopen(req, timeout=60) as response:
            if offset and (
                response.status != 206
                or not response.headers.get("Content-Range", "").startswith(f"bytes {offset}-")
            ):
                raise ValueError("Resume range not honored")
            with path.open("ab" if offset else "wb") as stream:
                shutil.copyfileobj(response, stream, 1024**2)
    if path.stat().st_size != cfg["size"]:
        raise ValueError("Unexpected archive size")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, cfg["algorithm"]).hexdigest()
    if digest != cfg["digest"]:
        raise ValueError("Checksum mismatch")
    with path.open("rb") as stream:
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    selected = []
    if source == "phenobench":
        dest = (root / source).resolve()
        dest.mkdir(exist_ok=True)
        with zipfile.ZipFile(path) as zipped:
            images = [Path(n) for n in zipped.namelist() if "/train/images/" in n and n.endswith(".png")]
            names = selected_phenobench(images)
            selected = ["PhenoBench/README.MD"]
            for p in names:
                selected.extend([str(p), str(p.parent.parent / "semantics" / p.name)])
            for name in selected:
                target = (dest / name).resolve()
                if not target.is_relative_to(dest):
                    raise ValueError("Unsafe archive path")
                target.parent.mkdir(parents=True, exist_ok=True)
                # ZipFile checks the selected member CRC on complete read.
                with zipped.open(name) as inp, target.open("wb") as out:
                    shutil.copyfileobj(inp, out, 1024**2)
    elif source.startswith("lcas_"):
        extract(path, root / source)
    report = dict(
        source=source,
        **cfg,
        sha256=sha,
        selected_members=selected,
        seconds=time.monotonic() - start,
        crc_verified=source != "resnet18",
        archive_preserved=True,
        archive_already_complete_on_entry=offset == cfg["size"],
        bytes_downloaded_this_invocation=cfg["size"] - offset,
        duration_scope="This invocation, including verification/extraction; excludes earlier cached downloads",
    )
    (root / (source + "_expansion_acquisition.json")).write_text(json.dumps(report, indent=2))
    out = Path("research/expansion/acquisition")
    out.mkdir(exist_ok=True, parents=True)
    (out / (source + ".json")).write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if k != "selected_members"}), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", choices=SOURCES)
    args = p.parse_args()
    acquire(args.source)
