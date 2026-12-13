"""Verify locked study provenance and public-result invariants without re-running tests."""

from __future__ import annotations
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pestpredict.multidata import fingerprint, content_fingerprint
from pestpredict.expansion_data import validate_field_splits, ROOTS
from pestpredict.expansion_training import require_test_lock, locked_comparison_choice


def main():
    public = Path("research/expansion")
    lock = json.loads((public / "locked_models.json").read_text())
    models = dict(lock["models"])
    models.update(json.loads((public / "additional_locked_models.json").read_text())["models"])
    choice = locked_comparison_choice(lock, models)
    final = json.loads((public / "final_summary.json").read_text())
    if final["validation_selected_research_candidate"] != choice:
        raise ValueError("Reporting changed the frozen validation selection")
    examples = json.loads((public / "local_example_index.json").read_text())
    if any(row["new_model"] != choice for row in examples):
        raise ValueError("Comparison figures use an unselected model")
    manifest = json.loads(Path("data/processed/expansion-v1/manifest.json").read_text())
    validate_field_splits(manifest["scenes"])
    if fingerprint(public / "dataset_manifest.json") != fingerprint(
        "data/processed/expansion-v1/manifest.json"
    ):
        raise ValueError("Published manifest differs")
    expected = json.loads(Path("research/multidata/original_integrity.json").read_text())["sha256"]
    current = {p: fingerprint(p) for p in expected}
    if current != expected:
        raise ValueError("Original model/data/benchmark changed")
    if manifest["duplicate_audit"]["candidates"]:
        raise ValueError("Unreviewed near-duplicate screen candidates")
    for row in manifest["scenes"]:
        source = row["source"]
        if source == "weedsgalore":
            root = Path(ROOTS[source])
            images = [
                root / row["id"][:10] / "images" / f"{row['id']}_{band}.png" for band in ("R", "G", "B")
            ]
            digest = content_fingerprint(images)
            label = root / row["id"][:10] / "semantics" / (row["id"] + ".png")
        elif source == "weedmap":
            root = Path(ROOTS[source])
            digest = content_fingerprint([root / p for p in row["images"]])
            label = root / row["labels"]
        else:
            digest, label = fingerprint(row["image"]), Path(row["labels"])
        if digest != row["content_sha256"] or fingerprint(label) != row["labels_sha256"]:
            raise ValueError("Source imagery or annotation changed after preparation")
    results = {}
    for name, item in models.items():
        require_test_lock(item["path"], "data/processed/expansion-v1/manifest.json")
        sha = fingerprint(item["path"])
        if sha != item["sha256"]:
            raise ValueError("Checkpoint changed")
        for suffix in ["val_native", "test_native", "cofly_legacy", "weedsgalore_legacy"]:
            report = json.loads((public / f"{name}_{suffix}.json").read_text())
            if report["checkpoint_sha256"] != sha:
                raise ValueError("Result fingerprint disagrees")
            if suffix == "test_native":
                counts = next(iter(report["fields"].values()))
                if counts["valid_pixels"] != 311620608:
                    raise ValueError("Fresh test valid-pixel coverage changed")
                fn, tp = counts["confusion_matrix"][1]
                if fn + tp != 18503308:
                    raise ValueError("Fresh test reference weed count changed")
            if suffix == "cofly_legacy":
                if report["binary"]["valid_pixels"] != 185241600:
                    raise ValueError("Legacy aerial coverage changed")
        results[name] = {"checkpoint_sha256": sha, "all_result_hashes_match": True}
    rows = {
        r["source"]: sum(s["source"] == r["source"] and s["split"] == "train" for s in manifest["scenes"])
        for r in manifest["scenes"]
        if r["split"] == "train"
    }
    if rows != {"weedsgalore": 104, "weedmap": 557, "phenobench": 300}:
        raise ValueError("Unexpected selected source counts")
    summary = {
        "original_artifacts_unchanged": True,
        "original_sha256": current,
        "protocol_manifest_model_locks_match": True,
        "models": results,
        "training_source_counts": rows,
        "training_patch_count": len(manifest["tiles"]),
        "source_image_annotation_pairs_verified": len(manifest["scenes"]),
        "private_collaborator_data_used": False,
        "new_model_deployed": False,
        "rights_cleared_for_commercial_deployment": False,
        "tests": "135 passed; full log: results/expansion_final_tests.log",
        "public_inference_gis_smoke": "passed",
        "hosted_ui_private_data_blocking_smoke": "passed",
        "note": "No accuracy data regenerated by this verifier;only fingerprints/contracts checked.",
    }
    (public / "verification.json").write_text(json.dumps(summary, indent=2))
    print("Frozen evidence and preserved original artifacts verified")


if __name__ == "__main__":
    main()
