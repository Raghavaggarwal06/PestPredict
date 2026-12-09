"""PestPredict local review workspace, backed by the callable ML/GIS package."""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
from PIL import Image
import streamlit as st
import streamlit.components.v1 as components

from .financial_ui import farmer_page, operator_page
from .demo import rethreshold
from .geospatial import export_zones
from .map_view import map_html
from .projects import probability_rgb, preview_probability, run_project, validate_upload_name
from .hosting import hosted_mode, output_directory, clear_session, public_build_revision
from .research_models import model_options, BASELINE_LABEL

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "samples"
CSS = """<style>
.stApp{background:#f5f7f2;color:#16352b;font-family:system-ui,sans-serif}
.block-container{max-width:1320px;padding-top:2.3rem;padding-bottom:3rem}
h1,h2,h3{letter-spacing:-.035em;color:#16352b}h1{font-weight:750}p{line-height:1.6}
[data-testid="stSidebar"]{background:#112d24}
[data-testid="stSidebar"] *{color:#e8efe8}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"]{color:#b8cbbb}
[data-testid="stMetric"]{background:white;border:1px solid #dce5d8;border-radius:12px;padding:18px}
[data-testid="stMetricLabel"]{font-size:.82rem;color:#496353}
[data-testid="stMetricValue"]{font-size:1.9rem;font-weight:650;color:#163c2d}
.hero{background:#163c2d;border-radius:18px;padding:32px 36px;color:white;margin:12px 0 24px}
.hero h1{color:white;font-size:2.7rem;max-width:780px;line-height:1.12;margin:12px 0}
.hero p{color:#cfdfce;max-width:690px;margin-bottom:4px}.eyebrow{font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:#d1eb99}
.badge{display:inline-block;border:1px solid #6c8f72;border-radius:20px;padding:4px 10px;color:#d1eb99;font-size:11px;margin-bottom:8px}
.section-label{font-size:11px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:#617861;margin:22px 0 4px}
.stButton>button[kind="primary"]{background:#234d35;border-color:#234d35;color:white;border-radius:8px}
.stButton>button{border-radius:8px}div[data-testid="stAlert"]{border-radius:9px}
hr{border-color:#dce5d8}.footer{font-size:12px;color:#617861;border-top:1px solid #dce5d8;padding-top:16px;margin-top:30px}
@media(max-width:700px){.hero{padding:22px}.hero h1{font-size:2rem}.block-container{padding-top:1.2rem}}
</style>"""


def read_json(path):
    return json.loads(Path(path).read_text())


def navigate(page, item=None):
    if item:
        st.session_state["active_item"] = item
        st.session_state["active_project"] = str(SAMPLES / "predictions" / item["id"])
    st.session_state["next_page"] = page
    st.rerun()


def active():
    folder = Path(st.session_state["active_project"])
    return folder, read_json(folder / "prediction.json")


def project_badge():
    item = st.session_state.get("active_item", {})
    st.caption(
        f"ACTIVE PROJECT · {item.get('title', 'Uploaded image')} · {item.get('kind', 'User-supplied imagery')}"
    )
    if item.get("synthetic"):
        st.info(
            "Synthetic GIS fixture with arbitrary test coordinates. This is not a real farm or field validation."
        )


def zone_summary(folder):
    path = Path(st.session_state.get("zones_path", str(folder / "candidate_zones.geojson")))
    # A prior project's export must not be displayed on a different image.
    stored = st.session_state.get("zones_project")
    if stored and stored != str(folder):
        path = folder / "candidate_zones.geojson"
    summary = path.with_suffix(".summary.json")
    return (read_json(summary), path) if summary.is_file() else (None, None)


def summary_cards(folder, meta):
    summary, _ = zone_summary(folder)
    a, b, c, d = st.columns(4)
    share = meta["flagged_pixel_share"]
    a.metric("Predicted weed pixels", f"{share:.2%}" if share is not None else "No valid data")
    if summary:
        b.metric(
            "Candidate treatment coverage",
            f"{summary['candidate_share']:.2%}"
            if summary["candidate_share"] is not None
            else "No eligible area",
        )
        c.metric("Valid analyzed area", f"{summary['raw_valid_field_area_m2'] / 4046.8564224:.4f} acres")
        d.metric("Candidate polygons", str(summary["zone_count"]))
    else:
        b.metric("Candidate treatment coverage", "Not generated")
        c.metric("Valid analyzed area", "Pixel space" if not meta["georeferenced"] else "Generate zones")
        d.metric("Valid pixels", f"{meta['valid_pixels']:,}")
    st.caption(
        "Predicted pixels and candidate coverage describe model outputs, not confirmed weeds or accuracy. Treatment area can change with filtering, buffering and exclusions."
    )


def dashboard(catalog):
    st.markdown(
        '<span class="eyebrow" style="color:#526b4d">FIELD INTELLIGENCE / RESEARCH WORKSPACE</span>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="hero"><span class="badge">RESEARCH PROTOTYPE</span><h1>From field imagery<br>to focused review.</h1><p>Automatic weed segmentation, transparent evidence, and geographic candidate zones. Built for the decisions that come before an application.</p></div>',
        unsafe_allow_html=True,
    )
    a, b, c, d = st.columns(4)
    a.metric("Measured weed F1", "81.57%")
    b.metric("Measured weed IoU", "68.87%")
    c.metric("Held-out source scenes", "26")
    d.metric("Independent test fields", "0")
    st.caption(
        "WeedsGalore: spatially held-out locations within ONE German maize field. These results do not establish Indiana performance."
    )
    st.caption(
        "This tool identifies potential weeds already visible in an image. It does not forecast future weed emergence or growth."
    )
    st.markdown('<div class="section-label">START A REVIEW</div>', unsafe_allow_html=True)
    st.subheader("Choose your sample project")
    cols = st.columns(3)
    for col, item in zip(cols, catalog[:3]):
        with col:
            st.image(str(SAMPLES / item["thumbnail"]))
            st.markdown(f"**{item['title']}**")
            st.caption("Real UAV imagery · verified CC BY 4.0 source · pixel-space labels")
            if st.button("Open analysis", key="open_" + item["id"], width="stretch"):
                navigate("Field Analysis", item)
    a, b = st.columns([2, 1])
    with a:
        st.subheader("A review workflow, with evidence attached")
        st.write(
            "1. Analyze imagery with a trained model.  2. Inspect probabilities and potential errors.  3. Refine candidate zones and export standard GIS polygons for operator review."
        )
    with b:
        st.markdown("**Explore the GIS sandbox**")
        st.caption(
            "Original synthetic imagery and arbitrary coordinates. Safely exercise geographic review and export."
        )
        if st.button("Open synthetic field", width="stretch"):
            navigate("Interactive Map", catalog[-1])


def field_analysis(catalog):
    st.title("Field analysis")
    st.write(
        "Identify potential weeds already visible in an image, without per-field training clicks. This is image classification at pixel level, not a forecast of future weeds."
    )
    with st.expander("Choose imagery and run analysis", expanded=True):
        source_mode = st.radio("Input source", ["Public sample", "Upload image"], horizontal=True)
        upload = None
        item = None
        if source_mode == "Public sample":
            chosen = st.selectbox(
                "Sample project", range(len(catalog)), format_func=lambda i: catalog[i]["title"]
            )
            item = catalog[chosen]
            source = SAMPLES / item["input"]
            st.caption(f"{item['kind']} · {item['attribution']} · {item['license']}")
            if st.button("Load saved results"):
                navigate("Field Analysis", item)
        else:
            upload = st.file_uploader("RGB GeoTIFF, PNG or JPEG", type=["tif", "tiff", "png", "jpg", "jpeg"])
            if hosted_mode():
                st.caption(
                    "Shared server: 20 MiB and 360,000 pixels per image (for example 600×600). Upload only public or explicitly authorized imagery; never Dhyan's private files. Download outputs before leaving."
                )
            else:
                st.caption(
                    "200 MiB upload / 50 million pixels per interactive job. Use the windowed CLI for larger local orthomosaics. No cloud upload is required."
                )
        choices = model_options(ROOT)
        selected_model = st.selectbox("Trained model", list(choices), index=0)
        checkpoint = choices[selected_model]
        if selected_model != BASELINE_LABEL:
            st.warning(
                "Local research candidate, explicitly selected. Historical benchmark cards still describe the original U-Net. "
                "One cotton-field test does not validate Indiana use. Combined-data model rights remain unresolved; "
                "do not upload or deploy these local weights."
            )
        with st.expander("Verified band settings"):
            indexes = st.text_input("Raster band indexes (1-based)", "1 2 3")
            names = st.text_input("Band names, in checkpoint order", "R G B")
            divisor = st.text_input("Normalization divisor (blank for uint8/uint16)", "")
            st.caption("RGB checkpoint only. Do not relabel NIR, red-edge or colored index imagery as RGB.")
        if st.button(
            "Run automatic analysis",
            type="primary",
            disabled=source_mode == "Upload image" and upload is None,
        ):
            run = output_directory(st.session_state, ROOT)
            try:
                bands = tuple(int(v) for v in indexes.split())
                scale = float(divisor) if divisor.strip() else None
                if source_mode == "Upload image":
                    validate_upload_name(upload.name, upload.size)
                    run.mkdir(parents=True)
                    source = run / f"input{Path(upload.name).suffix.lower()}"
                    source.write_bytes(upload.getbuffer())
                with st.status("Running automatic segmentation", expanded=True) as status:
                    progress = st.progress(0.0, text="Reading image and checkpoint")

                    def update(done, total, message):
                        progress.progress(done / total, text=f"{message}: {done}/{total}")

                    pred = run / "prediction"
                    meta = run_project(
                        source,
                        checkpoint,
                        pred,
                        bands=bands,
                        band_names=names.split(),
                        scale=scale,
                        progress=update,
                    )
                    if meta["georeferenced"] and meta["valid_pixels"]:
                        status.update(label="Creating geographic candidates")
                        export_zones(
                            pred / meta["mask"],
                            pred / "candidate_zones.geojson",
                            min_area_m2=0.01,
                            prediction_metadata=meta,
                        )
                    status.update(label="Analysis saved", state="complete", expanded=False)
                st.session_state["active_project"] = str(pred)
                st.session_state["active_item"] = item or {
                    "title": "Uploaded image",
                    "kind": "User-supplied imagery",
                }
                st.session_state.pop("zones_project", None)
                st.session_state.pop("zones_path", None)
                st.success("Analysis complete. Review model predictions below before drawing conclusions.")
            except ValueError as error:
                st.error(str(error))
            except Exception:
                st.error(
                    "Analysis could not finish. Check the image, band settings, checkpoint and available disk space. CLI commands and limits are in docs/QUICK_START.md."
                )
    folder, meta = active()
    project_badge()
    st.caption(
        f"Saved model: {meta.get('model_version', 'version not recorded; see fingerprint')} · "
        f"fingerprint {meta['model_identifier'][:12]} · saved sources: "
        f"{', '.join(meta.get('model_training_sources', [])) or 'not recorded'}"
    )
    summary_cards(folder, meta)
    with st.container():
        a, b = st.columns(2)
        a.image(str(folder / "original_preview.png"), caption="Original imagery · display preview")
        b.image(
            str(folder / "overlay.png"),
            caption=f"Predicted weed pixels · threshold {meta['threshold']:.2f} · unconfirmed",
        )
    p = preview_probability(folder)
    with st.expander("Weed probability heatmap"):
        st.image(
            probability_rgb(p),
            caption="Viridis: dark purple=0, yellow=1. Softmax output is not calibrated confidence.",
        )
    threshold = st.slider("Review threshold", 0.0, 1.0, float(meta["threshold"]), 0.01)
    st.caption(
        "Changing this review threshold does not change the published benchmark. Never tune a test-set benchmark using these examples."
    )
    if st.button("Apply threshold to saved probabilities"):
        dest = output_directory(st.session_state, ROOT) / "prediction"
        try:
            with st.spinner("Updating mask and overlay without running the model"):
                new = rethreshold(folder, threshold, dest)
                if new["georeferenced"] and new["valid_pixels"]:
                    export_zones(
                        dest / new["mask"],
                        dest / "candidate_zones.geojson",
                        min_area_m2=0.01,
                        prediction_metadata=new,
                    )
        except ValueError as error:
            st.error(str(error))
            return
        st.session_state["active_project"] = str(dest)
        st.session_state.pop("zones_project", None)
        st.session_state.pop("zones_path", None)
        st.rerun()
    a, b = st.columns(2)
    a.download_button("Download predicted mask", (folder / meta["mask"]).read_bytes(), file_name=meta["mask"])
    b.download_button(
        "Download probability raster",
        (folder / meta["probability"]).read_bytes(),
        file_name=Path(meta["probability"]).name,
    )
    if not meta["georeferenced"]:
        st.info(
            "This image has no embedded geographic reference. Outputs remain in pixel space; no geographic treatment polygons are created."
        )


def interactive_map():
    st.title("Interactive layer review")
    project_badge()
    folder, meta = active()
    summary_cards(folder, meta)
    _, zones = zone_summary(folder)
    components.html(map_html(folder, zones), height=565, scrolling=False)
    st.caption(
        f"Reference: {meta['crs'] or 'pixel space'} · source {meta['width']:,} × {meta['height']:,} pixels · display is a bounded preview. Polygon display is simplified and limited to 1,000 features; full-resolution exports retain complete geometry."
    )
    if st.button("Refine candidate treatment zones", type="primary"):
        navigate("Treatment Zones")


def treatment_zones():
    st.title("Candidate treatment zones")
    project_badge()
    folder, meta = active()
    st.info(
        "Predicted pixels → candidate GIS zones → operator review. An approved application prescription is NOT produced by this prototype. DJI/Hylio compatibility is unverified."
    )
    if not meta["georeferenced"]:
        st.warning(
            "No CRS/affine is available. Open the synthetic GIS sandbox or analyze a georeferenced GeoTIFF to create geographic candidates."
        )
        return
    a, b, c = st.columns(3)
    minimum = a.number_input("Minimum connected region (m²)", min_value=0.0, value=0.01, step=0.01)
    buffer = b.number_input("Treatment buffer (m)", min_value=0.0, value=0.0, step=0.1)
    merge = c.number_input("Merge gap distance (m)", min_value=0.0, value=0.0, step=0.1)
    reference = False
    if st.session_state.get("active_item", {}).get("synthetic"):
        reference = (
            st.radio("GIS input", ["Model prediction", "Synthetic reference mask (GIS test only)"])
            != "Model prediction"
        )
        if reference:
            st.warning(
                "Reference geometry generated in code. This exercises GIS operations only; it is NOT a model detection or field validation."
            )
    st.caption(
        "Merge uses metric dilation then erosion by half the gap distance; it can add connecting area and alter boundaries. Results are clipped again to valid coverage, boundary and exclusions."
    )
    a, b = st.columns(2)
    boundary = a.file_uploader(
        "Optional field boundary · WGS84 GeoJSON", type=["geojson", "json"], key="boundary"
    )
    exclusion = b.file_uploader(
        "Optional no-treatment zones · WGS84 GeoJSON", type=["geojson", "json"], key="exclusion"
    )
    if st.button("Generate reviewable zones", type="primary"):
        run = output_directory(st.session_state, ROOT)
        run.mkdir(parents=True)
        try:
            paths = []
            for upload, name in [(boundary, "boundary.geojson"), (exclusion, "exclusion.geojson")]:
                path = None
                if upload:
                    if upload.size > 2 * 1024 * 1024:
                        raise ValueError("Boundary files must be smaller than 2 MiB.")
                    path = run / name
                    path.write_bytes(upload.getbuffer())
                paths.append(path)
            with st.spinner("Polygonizing, projecting areas and applying review rules"):
                destination = run / "candidate_zones.geojson"
                zone_metadata = dict(meta)
                if reference:
                    zone_metadata.update(
                        source="Original synthetic reference mask; not model predictions",
                        model_identifier="synthetic-reference-not-model",
                        threshold=None,
                        source_kind="synthetic_reference",
                        synthetic=True,
                    )
                export_zones(
                    SAMPLES / "synthetic/reference_mask.tif" if reference else folder / meta["mask"],
                    destination,
                    min_area_m2=minimum,
                    buffer_m=buffer,
                    boundary=paths[0],
                    exclusions=paths[1],
                    prediction_metadata=zone_metadata,
                    merge_distance_m=merge,
                )
            st.session_state["zones_path"] = str(destination)
            st.session_state["zones_project"] = str(folder)
            st.success("Candidate zones generated. No spraying mission has been created.")
        except ValueError as error:
            st.error(str(error))
        except KeyError:
            st.error(
                "Check area/buffer values and valid WGS84 polygon GeoJSON. Legacy CRS members and non-geographic coordinates are unsupported."
            )
    summary, path = zone_summary(folder)
    if summary:
        if summary.get("source_kind") == "synthetic_reference":
            st.warning(
                "Showing SYNTHETIC REFERENCE candidate geometry, not the model-positive mask. Predicted pixel share still reports the actual model output."
            )
        summary_cards(folder, meta)
        st.caption(
            f"Saved export settings: minimum {summary['min_component_area_m2']} m² · buffer {summary['treatment_buffer_m']} m · merge {summary.get('merge_distance_m', 0)} m. Export reflects these settings, not unsaved control edits."
        )
        components.html(map_html(folder, path), height=565)
        st.download_button(
            "Download candidate GeoJSON",
            path.read_bytes(),
            file_name="candidate_treatment_zones.geojson",
            mime="application/geo+json",
        )
        st.download_button(
            "Download area and provenance report",
            path.with_suffix(".summary.json").read_bytes(),
            file_name="candidate_summary.json",
        )


def evaluation(catalog):
    st.title("Evidence, with its limits")
    report = read_json(ROOT / "results/test/metrics.json")
    metrics = report["model"]
    a, b, c, d = st.columns(4)
    for col, key, label in [
        (a, "precision", "Weed precision"),
        (b, "recall", "Weed recall"),
        (c, "f1", "Weed F1"),
        (d, "iou", "Weed IoU"),
    ]:
        col.metric(label, f"{metrics[key]:.2%}")
    st.warning(
        "ONE German maize field. Spatially held-out locations across repeat dates; acquisition sessions and field conditions are shared across splits. This is not independent-field or Indiana generalization evidence."
    )
    a, b = st.columns([1, 1.3])
    with a:
        st.markdown("**Full held-out test set**")
        st.write(
            "104 training / 26 validation / 26 test source scenes. Threshold 0.5, checkpoint epoch 19 selected by validation loss. Every valid pixel in every test scene was counted once after overlap blending."
        )
        st.write(
            f"9,360,000 valid pixels · true weed prevalence {metrics['weed_prevalence']:.2%} · predicted coverage {metrics['predicted_coverage']:.2%}."
        )
        st.table(
            {
                "Actual / predicted": ["Non-weed", "Weed"],
                "Predicted non-weed": [8727703, 61763],
                "Predicted weed": [135061, 435473],
            }
        )
    with b:
        path = ROOT / "results/test/confusion_matrix.png"
        if path.exists():
            st.image(str(path), caption="Actual complete-test confusion counts")
    choice = st.selectbox(
        "Inspect a labeled public example", range(3), format_func=lambda i: catalog[i]["title"]
    )
    item = catalog[choice]
    a, b, c, d = st.columns(4)
    a.image(str(SAMPLES / item["thumbnail"]), caption="Real original imagery · display stretch")
    truth = np.asarray(Image.open(SAMPLES / item["truth"]))
    colors = np.array([[120, 83, 45], [48, 158, 75], [235, 77, 61]], np.uint8)
    b.image(colors[truth], caption="Ground truth: soil/background brown · crop green · weed red")
    c.image(
        str(SAMPLES / "predictions" / item["id"] / "overlay.png"),
        caption="Actual model prediction · unconfirmed without reference",
    )
    probability = preview_probability(SAMPLES / "predictions" / item["id"], truth.shape)
    pred = probability >= 0.5
    error_image = np.zeros((*truth.shape, 3), np.uint8)
    error_image[pred & (truth == 2)] = [40, 190, 80]
    error_image[pred & (truth != 2)] = [245, 135, 45]
    error_image[~pred & (truth == 2)] = [60, 140, 240]
    d.image(error_image, caption="TP green · false positives orange · missed weeds blue")
    record = next(r for r in report["scene_metrics"] if r["scene"] == item["id"])
    st.caption(
        f"This scene’s measured IoU: {record['iou']:.2%}. Difficult early-stage weeds are included, not hidden by selecting only attractive examples. Full-set metrics above remain the published benchmark."
    )
    st.download_button(
        "Download full numerical evaluation",
        (ROOT / "results/test/metrics.json").read_bytes(),
        file_name="baseline_test_metrics.json",
    )


def research():
    st.title("Research before prescriptions")
    st.write(
        "PestPredict.AI is a Purdue-affiliated student startup project building a local ML + GIS research prototype. No formal Purdue endorsement is implied."
    )
    st.subheader("What the system does")
    st.write(
        "An RGB U-Net classifies pixels in the supplied image as background, crop or weed. Prediction means current-image classification, not forecasting future weed emergence or growth. Windowed inference blends overlapping tiles; GIS converts model-positive pixels into geographic candidate zones only when authentic CRS and affine metadata are present."
    )
    st.subheader("What remains unvalidated")
    st.write(
        "Indiana crops and farms; raw-sensor to RGB orthomosaic transfer; calibrated probability; agronomic treatment decisions; positional accuracy against surveyed checkpoints; savings; aircraft-specific imports."
    )
    st.markdown(
        "**Data credit:** Celikkan et al., *WeedsGalore*, WACV 2025 / GFZ. Public samples are adapted under CC BY 4.0. Synthetic GIS fixtures are original code-generated test data, not field validation."
    )
    st.markdown(
        "[Dataset and code source](https://github.com/GFZ/weedsgalore) · [Paper](https://arxiv.org/abs/2502.13103)"
    )
    st.caption(
        "See docs/MODEL_CARD.md, DATA_CARD.md, COMPETITIVE_RESEARCH.md and JUDGE_QA.md for evidence, licensing and claims."
    )


def main():
    st.set_page_config(page_title="PestPredict.AI · Field review", page_icon="🌱", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    catalog = read_json(SAMPLES / "catalog.json")
    if "active_project" not in st.session_state:
        st.session_state["active_project"] = str(SAMPLES / "predictions" / catalog[0]["id"])
        st.session_state["active_item"] = catalog[0]
    pages = [
        "Dashboard",
        "Field Analysis",
        "Interactive Map",
        "Treatment Zones",
        "Farmer Savings",
        "Operator Economics",
        "Model Evaluation",
        "Research / About",
    ]
    if os.environ.get("PESTPREDICT_PRIVATE_REVIEW") == "1" and not hosted_mode():
        pages.append("Dhyan Field Demo")
    if "next_page" in st.session_state:
        st.session_state["page"] = st.session_state.pop("next_page")
    with st.sidebar:
        st.markdown('## PestPredict<span style="color:#c8e990">.AI</span>', unsafe_allow_html=True)
        st.caption("FIELD REVIEW WORKSPACE")
        st.divider()
        page = st.radio("Workspace", pages, key="page", label_visibility="collapsed")
        st.divider()
        st.markdown("**Research prototype**")
        st.caption(
            "Not validated for autonomous spraying. All treatment polygons require agronomist/operator review."
        )
        st.caption(
            "Shared CPU server · no per-field training clicks · standard GIS output"
            if hosted_mode()
            else "Local processing · no per-field training clicks · standard GIS output"
        )
        if hosted_mode() and st.button("Clear my session files"):
            clear_session(st.session_state)
            st.session_state["next_page"] = "Dashboard"
            st.rerun()
    if hosted_mode() and page not in ("Farmer Savings", "Operator Economics"):
        st.info(
            "Free shared demo · CPU analysis of small images · temporary session files. Uploads are processed on this hosting server. Use public/authorized data only; no confidential farm imagery. Download results before the server sleeps or restarts."
        )
    if page == "Dashboard":
        dashboard(catalog)
    elif page == "Field Analysis":
        field_analysis(catalog)
    elif page == "Interactive Map":
        interactive_map()
    elif page == "Treatment Zones":
        treatment_zones()
    elif page == "Farmer Savings":
        farmer_page(ROOT)
    elif page == "Operator Economics":
        operator_page()
    elif page == "Model Evaluation":
        evaluation(catalog)
    elif page == "Research / About":
        research()
    elif page == "Dhyan Field Demo":
        from .dhyan_ui import render_dhyan_demo

        render_dhyan_demo(ROOT / ".private/dhyan_demo")
    if page not in ("Farmer Savings", "Operator Economics"):
        st.markdown(
            '<div class="footer">Research prototype — not validated for autonomous spraying. Predictions are unverified; candidate GIS zones are not approved application prescriptions.</div>',
            unsafe_allow_html=True,
        )
    revision = public_build_revision()
    if revision:
        st.caption(f"Public build · {revision}")
