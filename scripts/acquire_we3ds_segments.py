"""Resume WE3DS selection using two streamed ZIP spans, respecting rate limits.

One RGB span avoids thousands of member HTTP requests. Depth is omitted and only
protocol-selected RGB/labels are extracted. Full spans are never loaded in RAM.
"""

from __future__ import annotations
import hashlib
import json
import shutil
import struct
import sys
import time
import urllib.error
import urllib.request
import zipfile
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import acquire_multidata as remote

URL = "https://zenodo.org/records/7457983/files/WE3DS.zip?download=1"
SIZE = 10780359401


def request(url, start, count):
    for attempt in range(8):
        try:
            r = urllib.request.urlopen(
                urllib.request.Request(url, headers={"Range": f"bytes={start}-{start + count - 1}"}),
                timeout=120,
            )
            if r.status != 206 or not r.headers.get("Content-Range", "").startswith(
                f"bytes {start}-{start + count - 1}/"
            ):
                r.close()
                raise ValueError("Range not honored")
            return r
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 7:
                raise
            delay = max(
                30 * 2**attempt,
                int(exc.headers.get("Retry-After", "0"))
                if exc.headers.get("Retry-After", "0").isdigit()
                else 0,
            )
            print("Server throttling;waitingseconds", delay, flush=True)
            time.sleep(delay)
        except OSError:
            if attempt == 7:
                raise
            time.sleep(min(60, 5 * 2**attempt))


def small_range(url, start, count):
    with request(url, start, count) as r:
        b = r.read(count + 1)
        if len(b) != count:
            raise ValueError("Truncatedrange")
        return b


def stream(start, end, path):
    size = end - start
    offset = path.stat().st_size if path.exists() else 0
    if offset > size:
        raise ValueError("Cachedspan exceeds expectedsize")
    while offset < size:
        try:
            with request(URL, start + offset, size - offset) as r, path.open("ab") as out:
                while chunk := r.read(1024**2):
                    out.write(chunk)
                    offset += len(chunk)
        except OSError:
            offset = path.stat().st_size
            print("Resumingspan at", offset, flush=True)
    if path.stat().st_size != size:
        raise ValueError("Span size mismatch")
    return size


def main():
    start_time = time.monotonic()
    root = Path("data/raw/we3ds")
    root.mkdir(parents=True, exist_ok=True)
    cache = Path("data/raw/we3ds_segments")
    cache.mkdir(exist_ok=True)
    meta = cache / "zip_index.local.json"
    if meta.exists():
        infos = json.loads(meta.read_text())
    else:
        remote.ranged = small_range
        with zipfile.ZipFile(remote.RemoteZip(URL, SIZE)) as z:
            infos = [
                dict(
                    name=i.filename,
                    size=i.file_size,
                    compressed=i.compress_size,
                    offset=i.header_offset,
                    crc=i.CRC,
                    method=i.compress_type,
                )
                for i in z.infolist()
            ]
        meta.write_text(json.dumps(infos))
    plan = json.loads(Path("research/improvement/we3ds_split_plan.json").read_text())
    ids = {r["id"] for r in plan["rows"] if r["split"] != "excluded_buffer"}
    groups = {
        prefix: [i for i in infos if i["name"].startswith(prefix) and i["size"] > 0]
        for prefix in ["images/", "annotations/segmentation/SegmentationLabel/"]
    }
    spans = {}
    members = []
    downloaded = 0
    for k, entries in groups.items():
        lo = min(i["offset"] for i in entries)
        last = max(entries, key=lambda i: i["offset"])
        hi = last["offset"] + 30 + len(last["name"].encode()) + last["compressed"] + 65536
        # Include the local extra-field allowance while keeping spans disjoint
        # from adjacent depth payload;actualmember boundaries verified below.
        next_offsets = [i["offset"] for i in infos if i["offset"] > last["offset"]]
        hi = min(next_offsets) if next_offsets else hi
        if hi - lo > 8 * 1024**3 or shutil.disk_usage(cache).free < 2 * (hi - lo) + 5 * 1024**3:
            raise OSError("Download/disk budget exceeded")
        path = cache / ("rgb.span" if k == "images/" else "labels.span")
        before = path.stat().st_size if path.exists() else 0
        print("Streaming", k, "bytes", hi - lo, flush=True)
        stream(lo, hi, path)
        downloaded += path.stat().st_size - before
        spans[k] = {"start": lo, "bytes": hi - lo}
        with path.open("rb") as inp:
            for info in entries:
                if Path(info["name"]).stem not in ids:
                    continue
                inp.seek(info["offset"] - lo)
                header = inp.read(30)
                nl, el = struct.unpack_from("<HH", header, 26)
                inp.seek(nl + el, 1)
                payload = inp.read(info["compressed"])
                data = (
                    zlib.decompress(payload, -15)
                    if info["method"] == 8
                    else payload
                    if info["method"] == 0
                    else None
                )
                if data is None or len(data) != info["size"] or zlib.crc32(data) != info["crc"]:
                    raise ValueError("Selectedmember CRC/size mismatch")
                dest = (root / info["name"]).resolve()
                if not dest.is_relative_to(root.resolve()):
                    raise ValueError("Unsafearchivepath")
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                members.append(
                    {
                        "member": info["name"],
                        "bytes": len(data),
                        "crc32": f"{info['crc']:08x}",
                        "sha256": hashlib.sha256(data).hexdigest(),
                    }
                )
        print("Extractedselectedmembers", len(members), flush=True)
    report = {
        "url": URL,
        "archive_bytes": SIZE,
        "whole_archive_md5_verified": False,
        "official_archive_md5": "5cde8a1ea6839787732fa7fa3fa86761",
        "transport": "Two resumed streamedcontiguousZIPspans toreduceHTTPload after429;depthomitted",
        "spans": spans,
        "bytes_downloaded_this_invocation": downloaded,
        "selected_images": len(ids),
        "verification": "eachselectedmemberCRC+size+SHA256;notwholearchiveMD5",
        "members": members,
        "seconds": time.monotonic() - start_time,
        "precise_geolocation_published": False,
    }
    Path("research/improvement/we3ds_acquisition.json").write_text(json.dumps(report, indent=2))
    print("WE3DSselectedsubsetcomplete", report["seconds"], flush=True)


if __name__ == "__main__":
    main()
