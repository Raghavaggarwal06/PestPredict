"""Check acquired annotation palettes, RGB contracts, dates, and training radiometry."""

import sys
import json
import subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
from PIL import Image
from pestpredict.expansion_data import read_expansion
from pestpredict.multidata import fingerprint


def main():
    m = json.loads(Path("data/processed/expansion-v1/manifest.json").read_text())
    report = {}
    for source in sorted({r["source"] for r in m["scenes"]}):
        rows = [r for r in m["scenes"] if r["source"] == source]
        item = dict(
            images=len(rows),
            splits=sorted({r["split"] for r in rows}),
            field_groups=sorted({r["field_group"] for r in rows}),
            class_pixels=np.sum([r["class_pixels"] for r in rows], axis=0).tolist(),
            gsd_m=sorted({r["gsd_m"] for r in rows if r["gsd_m"] is not None}),
            normalization="uint8/255;uint16/65535;no fitted per-image display stretch",
        )
        if rows[0]["split"] == "train":
            # Training inputs only. A fixed spatial8x stride bounds audit memory.
            arrays = []
            for row in rows:
                image, target = read_expansion(row)
                arrays.append(image[:, ::8, ::8][:, target[::8, ::8] != 255])
            samples = np.concatenate(arrays, axis=1)
            item["statistics_scope"] = "Fixed8px stride; annotation-valid training pixels only"
            item["training_rgb_quantiles_01_50_99"] = np.quantile(samples, [0.01, 0.5, 0.99], axis=1).tolist()
            item["training_mean_rgb"] = samples.mean(1).tolist()
        report[source] = item
    cw = Path("data/raw/cwfid")
    paths = sorted(cw.glob("images/*png"))
    report["cwfid_excluded"] = dict(
        images=len(paths),
        first_and_third_channel_identical_all_images=all(
            np.array_equal((a := np.array(Image.open(p)))[:, :, 0], a[:, :, 2]) for p in paths
        )
        if paths
        else None,
        reason="R-NIR-R acquisition;not RGB;no masks enter experiment",
        revision=subprocess.check_output(["git", "-C", str(cw), "rev-parse", "HEAD"], text=True).strip(),
    )
    report["carrotweed_revision"] = subprocess.check_output(
        ["git", "-C", "data/raw/carrotweed", "rev-parse", "HEAD"], text=True
    ).strip()
    report["manifest_sha256"] = fingerprint("data/processed/expansion-v1/manifest.json")
    report["rice_access"] = {
        "official_metadata_url": "https://data.mendeley.com/datasets/vt4s83pxx6/1",
        "official_bytes": 5287951115,
        "official_sha256": "e1cf031bc912da195ed61b7c0ea9016c8cffaf587ed82b5fd8b20ef06f386395",
        "payload_downloaded": False,
        "error": "403 Cloudflare challenge on file links; normalDownloadAll S3redirect also403;no bypass or data inference",
    }
    Path("research/expansion/payload_audit.json").write_text(json.dumps(report, indent=2))
    print("Saved payload audit")


if __name__ == "__main__":
    main()
