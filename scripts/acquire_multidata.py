"""Acquire official research archives with bounded ranged reads and verified integrity.

No credentials, private imagery, or public artifact uploads are involved.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import shutil
import struct
import time
import urllib.request
import zipfile
import zlib

ETH = "https://www.research-collection.ethz.ch/server/api/core/bitstreams/"
WEEDMAP_URL = ETH + "3f3f5565-f89c-4dbf-b074-b695fc8121d5/content"
COFLY_URL = "https://zenodo.org/records/6697343/files/CoFly-WeedDB.zip?download=1"


def ranged(url, start, count):
    for attempt in range(4):
        try:
            request = urllib.request.Request(url, headers={"Range": f"bytes={start}-{start + count - 1}"})
            with urllib.request.urlopen(request, timeout=60) as response:
                expected = f"bytes {start}-{start + count - 1}/"
                if response.status != 206 or not response.headers.get("Content-Range", "").startswith(
                    expected
                ):
                    raise ValueError("Server did not honor the requested byte range")
                data = response.read(count + 1)
                if len(data) != count:
                    raise ValueError("Truncated ranged response")
                return data
        except (OSError, ValueError):
            if attempt == 3:
                raise
            time.sleep(attempt + 1)


class RemoteZip(io.RawIOBase):
    def __init__(self, url, size):
        self.url, self.size, self.position = url, size, 0

    def seekable(self):
        return True

    def seek(self, offset, whence=0):
        self.position = offset + (0 if whence == 0 else self.position if whence == 1 else self.size)
        return self.position

    def tell(self):
        return self.position

    def read(self, size=-1):
        size = min(self.size - self.position, size if size >= 0 else self.size)
        if size <= 0:
            return b""
        data = ranged(self.url, self.position, size)
        self.position += size
        return data


def download_parts(url, start, size, directory, prefix=None, workers=6):
    directory.mkdir(parents=True, exist_ok=True)
    step = 8 * 1024**2
    tasks = [(i, start + i, min(step, size - i)) for i in range(0, size, step)]

    def one(task):
        relative, offset, count = task
        path = directory / f"{relative:012d}.part"
        if path.is_file() and path.stat().st_size == count:
            return path
        if prefix and prefix.is_file() and prefix.stat().st_size >= offset + count:
            with prefix.open("rb") as stream:
                stream.seek(offset)
                data = stream.read(count)
        else:
            data = ranged(url, offset, count)
        temporary = path.with_suffix(".tmp")
        temporary.write_bytes(data)
        temporary.replace(path)
        print(f"Received {relative + count:,}/{size:,} bytes", flush=True)
        return path

    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(one, tasks))


def extract(archive, output):
    output.mkdir(parents=True, exist_ok=True)
    root = output.resolve()
    with zipfile.ZipFile(archive) as zipped:
        for entry in zipped.infolist():
            if "__MACOSX" in Path(entry.filename).parts or entry.filename.endswith(".DS_Store"):
                continue
            dest = (root / entry.filename).resolve()
            if not dest.is_relative_to(root) or (entry.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError("Unsafe archive member")
            if entry.is_dir():
                dest.mkdir(parents=True, exist_ok=True)
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zipped.open(entry) as source, dest.open("wb") as target:
                shutil.copyfileobj(source, target, 1024**2)  # ZipFile verifies member CRC on EOF.


def acquire(source, root, workers=6):
    root.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    if source == "weedmap":
        reader = RemoteZip(WEEDMAP_URL, 2294199316)
        with zipfile.ZipFile(reader) as zipped:
            info = zipped.getinfo("Tiles/RedEdge.zip")
        header = ranged(WEEDMAP_URL, info.header_offset, 30)
        name_len, extra_len = struct.unpack_from("<HH", header, 26)
        start = info.header_offset + 30 + name_len + extra_len
        parts = download_parts(
            WEEDMAP_URL,
            start,
            info.compress_size,
            root / "weedmap_parts",
            root / "WeedMap-Tiles.zip",
            workers,
        )
        archive = root / "WeedMap-RedEdge.zip"
        temporary = archive.with_suffix(".assembling")
        decoder = zlib.decompressobj(-15)
        crc, count = 0, 0
        with temporary.open("wb") as stream:
            for part in parts:
                data = decoder.decompress(part.read_bytes())
                stream.write(data)
                crc, count = zlib.crc32(data, crc), count + len(data)
            data = decoder.flush()
            stream.write(data)
            crc, count = zlib.crc32(data, crc), count + len(data)
        if crc != info.CRC or count != info.file_size or not decoder.eof:
            raise ValueError("Selected official ZIP member integrity mismatch")
        temporary.replace(archive)
        verification = {"official_member_crc32": f"{crc:08x}", "bytes": count}
        extract(archive, root / "weedmap")
    elif source == "cofly":
        archive = root / "CoFly-WeedDB.zip"
        parts = download_parts(COFLY_URL, 0, 1198780322, root / "cofly_parts", archive, workers)
        temporary = archive.with_suffix(".assembling")
        with temporary.open("wb") as stream:
            for part in parts:
                with part.open("rb") as chunk:
                    shutil.copyfileobj(chunk, stream)
        with temporary.open("rb") as stream:
            md5 = hashlib.file_digest(stream, "md5").hexdigest()
        if md5 != "006db24a62311a9bdf5636b92a8c0da3":
            raise ValueError("Zenodo archive MD5 mismatch")
        temporary.replace(archive)
        verification = {"official_md5": md5, "bytes": archive.stat().st_size}
        extract(archive, root / "cofly")
    else:
        raise ValueError("Unsupported source")
    with archive.open("rb") as stream:
        verification["sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
    verification.update(source=source, seconds=time.monotonic() - started)
    (root / f"{source}_acquisition.json").write_text(json.dumps(verification, indent=2))
    print(json.dumps(verification), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=["weedmap", "cofly"])
    parser.add_argument("--root", type=Path, default=Path("data/raw"))
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    acquire(args.source, args.root, args.workers)
