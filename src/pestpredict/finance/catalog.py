"""Dated, source-backed identity records; no compatibility inference or rates."""

import json
from pathlib import Path


def load_catalog():
    try:
        return json.loads(Path(__file__).with_name("herbicides.json").read_text())
    except (OSError, ValueError):
        return {"products": [], "sources": [], "unavailable": True}


def label_warnings(product, crop):
    warnings = [
        "Current Indiana label compliance is NOT established. Verify container label, state registration, "
        "crop traits/stage, application method, restrictions and any required bulletins with your agronomist."
    ]
    if not product or product.get("verification") != "source-verified identity":
        warnings.append(
            "Custom/unverified product: identity, crop registration, restrictions and formulation are unverified."
        )
    if not product or crop not in product.get("crop_contexts", []):
        warnings.append(
            "Selected crop has no sourced use context in this catalog; do not infer compatibility."
        )
    warnings.append(
        "No product, rate or weed-control effectiveness is recommended. Some residual/broadcast programs require whole-field coverage."
    )
    return warnings
