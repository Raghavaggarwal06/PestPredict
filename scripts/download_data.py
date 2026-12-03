"""Bounded official downloads. No full orthomosaic archive is downloaded."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import urllib.request
import zipfile
import zlib
import struct
import ssl
import certifi

BASE = "https://doidata.gfz.de/weedsgalore_e_celikkan_2024/"
LABEL_SHA = "5d8395c274d990cd8fbfa728445f65c398be2b5d777bd5145eb9ae5ca4d9b68c"
TLS = ssl.create_default_context(cafile=certifi.where())


def download_labels(root):
    dest = root / "weedsgalore-dataset.zip"
    if not dest.exists():
        if shutil.disk_usage(root).free < 2_000_000_000:
            raise RuntimeError("Need at least 2 GB free")
        tmp = dest.with_suffix(".partial")
        request = urllib.request.Request(BASE + dest.name)
        with urllib.request.urlopen(request, timeout=60, context=TLS) as response, tmp.open("wb") as f:
            total = 0
            while block := response.read(1 << 20):
                total += len(block)
                if total > 400_000_000:
                    raise RuntimeError("Download exceeds verified size budget")
                f.write(block)
        tmp.rename(dest)
    digest = hashlib.file_digest(dest.open("rb"), "sha256").hexdigest()
    if digest != LABEL_SHA:
        raise RuntimeError("Archive SHA256 mismatch; not extracting")
    with zipfile.ZipFile(dest) as z:
        for member in z.infolist():
            if not (root / member.filename).resolve().is_relative_to(root.resolve()):
                raise ValueError("Unsafe archive path")
        z.extractall(root)
    print(root / "weedsgalore-dataset")


def download_field(root):
    """Known ZIP member from inspected central directory; raw deflate + CRC validation."""
    dest = root / "2023-06-06_om.tif"
    if dest.exists():
        raise FileExistsError(dest)
    if shutil.disk_usage(root).free < 3_000_000_000:
        raise RuntimeError("Need at least 3 GB free")
    offset, compressed, raw_size, expected_crc = 82, 1312620675, 1373217758, 139527602
    end = 1312620855
    request = urllib.request.Request(
        BASE + "weedsgalore-orthomosaic.zip", headers={"Range": f"bytes={offset}-{end}"}
    )
    tmp = dest.with_suffix(".partial")
    with urllib.request.urlopen(request, timeout=120, context=TLS) as response:
        if response.status != 206 or not response.headers.get("Content-Range", "").startswith(
            f"bytes {offset}-{end}/"
        ):
            raise RuntimeError("Server did not honor bounded Range request; refusing whole archive")
        header = response.read(30)
        values = struct.unpack("<4s5H3I2H", header)
        if values[0] != b"PK\x03\x04" or values[3] != 8:
            raise RuntimeError("Unexpected ZIP header/compression")
        name = response.read(values[-2]).decode()
        response.read(values[-1])
        if name != "weedsgalore-orthomosaic/2023-06-06_om.tif":
            raise RuntimeError("Wrong remote ZIP member")
        dec = zlib.decompressobj(-15)
        remaining, written, crc = compressed, 0, 0
        with tmp.open("wb") as out:
            while remaining:
                block = response.read(min(1 << 20, remaining))
                if not block:
                    raise RuntimeError("Truncated download")
                remaining -= len(block)
                raw = dec.decompress(block)
                written += len(raw)
                if written > raw_size:
                    raise RuntimeError("Unexpected decompressed size")
                crc = zlib.crc32(raw, crc)
                out.write(raw)
                if remaining % (64 << 20) < (1 << 20):
                    print(
                        f"{(compressed - remaining) / 1e6:.0f}/{compressed / 1e6:.0f} MB downloaded",
                        flush=True,
                    )
            tail = dec.flush()
            written += len(tail)
            crc = zlib.crc32(tail, crc)
            out.write(tail)
    if written != raw_size or crc != expected_crc or not dec.eof:
        raise RuntimeError("ZIP size/CRC verification failed")
    tmp.rename(dest)
    provenance = {
        "url": BASE + "weedsgalore-orthomosaic.zip",
        "member": name,
        "byte_range": [offset, end],
        "compressed_bytes": compressed,
        "uncompressed_bytes": written,
        "crc32": crc,
        "sha256": hashlib.file_digest(dest.open("rb"), "sha256").hexdigest(),
    }
    dest.with_suffix(".provenance.json").write_text(json.dumps(provenance, indent=2))
    print(dest)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", default="data/raw")
    p.add_argument("--orthomosaic", action="store_true")
    p.add_argument("--allow-large-download", action="store_true")
    a = p.parse_args()
    root = Path(a.output)
    root.mkdir(parents=True, exist_ok=True)
    if a.orthomosaic:
        if not a.allow_large_download:
            p.error("The 1.31 GB field download requires --allow-large-download after user approval")
        download_field(root)
    else:
        download_labels(root)
