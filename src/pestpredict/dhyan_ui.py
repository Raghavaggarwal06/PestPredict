"""Saved-only private view: never opens the orthomosaic or invokes a model."""

import json
from pathlib import Path


def saved_path(root, relative):
    path = (Path(root) / relative).resolve()
    if not path.is_relative_to(Path(root).resolve()):
        raise ValueError("Saved artifact path escapes private demo directory")
    return path


def load_saved_demo(root):
    metadata = json.loads((Path(root) / "demo.json").read_text())
    if metadata["threshold"] != 0.5 or metadata["region_size"] != 512:
        raise ValueError("Dhyan demo requires saved 512px regions at frozen threshold 0.5")
    if not 20 <= metadata["region_count"] <= 30 or len(metadata["regions"]) != metadata["region_count"]:
        raise ValueError("Expected 20–30 completely processed saved regions")
    return metadata


def render_dhyan_demo(root):
    import streamlit as st

    root = Path(root)
    st.subheader("Dhyan Field Demo")
    st.warning(
        "Private local review only. Usage and competition-display permissions are unconfirmed. Do not publish screenshots or upload these data."
    )
    st.info(
        "Unverified model predictions on independently sourced imagery. No expert ground truth or accuracy measurement is available."
    )
    if not (root / "demo.json").is_file():
        st.info(
            "Saved private regions are not prepared. Follow docs/DHYAN_DEMO.md locally; this view never processes the orthomosaic."
        )
        return
    try:
        data = load_saved_demo(root)
    except (ValueError, OSError, KeyError) as error:
        st.error(f"Cannot load saved demo: {error}")
        return
    st.caption(
        f"{data['region_count']} saved 512×512 regions · fixed threshold 0.5 · checkpoint {data['checkpoint_sha256'][:12]}"
    )
    st.caption(
        "RGB is shown without display stretching. Green appearance was used only for prediction-independent sampling; it is not a weed label."
    )
    chosen = st.selectbox("Saved region", [r["region_id"] for r in data["regions"]], key="dhyan_region")
    region = next(r for r in data["regions"] if r["region_id"] == chosen)
    a, b, c = st.columns(3)
    a.image(str(saved_path(root, region["original"])), caption=f"{chosen}: original RGB")
    b.image(
        str(saved_path(root, region["probability_preview"])),
        caption="Uncalibrated weed softmax: black=0, white=1",
    )
    c.image(str(saved_path(root, region["overlay"])), caption="Red: predicted weed at p≥0.5 — unconfirmed")
    a, b, c = st.columns(3)
    a.metric("Predicted positive pixel share", f"{region['predicted_pixel_share']:.2%}")
    b.metric("Candidate region area", f"{region['candidate_area_m2']:.4f} m²")
    c.metric("Candidate polygon count", str(region["zone_count"]))
    st.caption(
        "Coverage and candidate area are model outputs, not accuracy, confirmed infestation, or herbicide savings. Zero treatment buffer and no component-area filtering. No authoritative field/no-treatment boundary has been supplied."
    )
    for label, key, mime in [
        ("Download original georeferenced region (private)", "crop", "image/tiff"),
        ("Download probability raster (private)", "probability", "image/tiff"),
        ("Download predicted mask (private)", "mask", "image/tiff"),
        ("Download candidate GeoJSON (private)", "zones", "application/geo+json"),
    ]:
        path = saved_path(root, region[key])
        st.download_button(
            label, path.read_bytes(), file_name=f"{chosen}_{path.name}", mime=mime, key=f"dhyan_{key}"
        )
    st.caption(
        f"Preparation: {data['preparation_seconds']:.1f}s · inference/export/verification: {data['prediction_export_verification_seconds']:.1f}s. Saved outputs only; changing region does not run inference."
    )
    with st.expander("Blinded agronomist annotation kit"):
        st.write(
            "Give an authorized agronomist only annotations_blind.zip. It contains originals, validity masks and blank templates, with no predictions, geographic coordinates, checkpoint information, or sampling scores. Do not show this prediction page while labels are being made."
        )
        st.write(
            "Classes: background=0, crop=1, weed=2, uncertain=3. Reserved: outside imagery=254, not yet annotated=255. The supplied templates are unannotated, not all-background ground truth."
        )
        kit = root / "annotations_blind.zip"
        st.download_button(
            "Download blinded annotation kit (private)",
            kit.read_bytes(),
            file_name="dhyan_annotations_blind.zip",
            mime="application/zip",
            key="dhyan_annotations",
        )
