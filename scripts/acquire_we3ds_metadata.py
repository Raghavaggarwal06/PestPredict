"""Fetch/verify small official metadata; GPS contents stay in ignored data/raw."""

import hashlib
import json
import struct
import zipfile
import zlib
from pathlib import Path
import acquire_multidata as remote
from acquire_we3ds_segments import URL, SIZE, small_range


def main():
    root = Path("data/raw/we3ds_metadata")
    root.mkdir(parents=True, exist_ok=True)
    index = Path("data/raw/we3ds_segments/zip_index.local.json")
    remote.ranged = small_range
    if index.exists():
        entries = json.loads(index.read_text())
    else:
        with zipfile.ZipFile(remote.RemoteZip(URL, SIZE)) as z:
            entries = [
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
        index.parent.mkdir(parents=True, exist_ok=True)
        index.write_text(json.dumps(entries))
    report = []
    for name in ["class_names.txt", "class_colors.txt", "info.csv", "train.txt", "test.txt"]:
        info = next(i for i in entries if i["name"] == name)
        dest = root / name
        if dest.exists():
            data = dest.read_bytes()
        else:
            header = small_range(URL, info["offset"], 30)
            nl, el = struct.unpack_from("<HH", header, 26)
            payload = small_range(URL, info["offset"] + 30 + nl + el, info["compressed"])
            data = zlib.decompress(payload, -15) if info["method"] == 8 else payload
            if len(data) != info["size"] or zlib.crc32(data) != info["crc"]:
                raise ValueError("Metadata CRC/size mismatch")
            dest.write_bytes(data)
        if len(data) != info["size"] or zlib.crc32(data) != info["crc"]:
            raise ValueError("Cached metadata changed")
        report.append(
            dict(
                name=name,
                bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest(),
                crc32=f"{info['crc']:08x}",
            )
        )
    Path("research/improvement/we3ds_metadata_acquisition.json").write_text(
        json.dumps(dict(url=URL, members=report, coordinate_contents_published=False), indent=2)
    )
    print("Verified metadata files:", len(report))


if __name__ == "__main__":
    main()
