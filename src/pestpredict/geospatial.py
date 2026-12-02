"""Independent raster-to-candidate-zone conversion; WGS84 GeoJSON only."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from pyproj import CRS, Transformer
import rasterio
from rasterio.features import shapes
from shapely import make_valid, transform as coordinate_transform
from shapely.geometry import shape, mapping, Polygon, MultiPolygon, GeometryCollection
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from .hosting import hosted_mode, hosted_job, HOSTED_MAX_COMPONENTS


def project(function, geometry):
    """Vectorized Shapely 2 transform; avoid Python recursion per polygon/vertex."""
    return coordinate_transform(geometry, lambda xy: np.column_stack(function(xy[:, 0], xy[:, 1])))


def polygons(geometry):
    if isinstance(geometry, Polygon):
        yield geometry
    elif isinstance(geometry, (MultiPolygon, GeometryCollection)):
        for part in geometry.geoms:
            yield from polygons(part)


def polygonize(mask, transform, valid=None, dissolve=True):
    mask = np.asarray(mask, dtype=np.uint8)
    if valid is None:
        valid = np.ones(mask.shape, bool)
    if mask.shape != valid.shape:
        raise ValueError("Mask/validity shape mismatch")
    selected = valid & (mask == 1)
    components = []
    for g, value in shapes(mask, mask=selected, transform=transform):
        if value == 1:
            if hosted_mode() and len(components) >= HOSTED_MAX_COMPONENTS:
                raise ValueError("This mask has too many regions for the free server. Process it locally.")
            components.append(shape(g))
    # Raster connected components already do not overlap. Keep them separate until
    # area filtering, instead of dissolving thousands of tiny regions first.
    return unary_union(components) if dissolve else GeometryCollection(components)


def local_metric_crs(geometry, source_crs):
    crs = CRS(source_crs)
    to_wgs = Transformer.from_crs(crs, "EPSG:4326", always_xy=True).transform
    extent = project(to_wgs, geometry)
    if extent.is_empty:
        raise ValueError("No valid field area")
    lon, lat = extent.centroid.x, extent.centroid.y
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise ValueError("Invalid geographic extent")
    if extent.bounds[2] - extent.bounds[0] > 6 or extent.bounds[3] - extent.bounds[1] > 6:
        raise ValueError("Input exceeds local field scale; supply regional processing")
    return CRS.from_proj4(f"+proj=laea +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m +no_defs")


def read_geojson(path, metric_crs):
    data = json.loads(Path(path).read_text())
    if "crs" in data:
        raise ValueError("Supply RFC 7946 GeoJSON in WGS84 without a legacy crs member")
    if data["type"] == "FeatureCollection":
        items = [shape(f["geometry"]) for f in data["features"] if f.get("geometry")]
    elif data["type"] == "Feature":
        items = [shape(data["geometry"])]
    else:
        items = [shape(data)]
    geometry = unary_union([p for item in items for p in polygons(make_valid(item))])
    if geometry.is_empty:
        raise ValueError("Boundary/exclusion file contains no polygons")
    bounds = geometry.bounds
    if not np.isfinite(bounds).all() or not (
        -180 <= bounds[0] <= bounds[2] <= 180 and -90 <= bounds[1] <= bounds[3] <= 90
    ):
        raise ValueError("Boundary/exclusion coordinates must be WGS84 longitude/latitude")
    return project(Transformer.from_crs(4326, metric_crs, always_xy=True).transform, geometry)


def generate_zones(
    mask,
    valid,
    transform,
    crs,
    min_area_m2=0.0,
    buffer_m=0.0,
    boundary=None,
    exclusions=None,
    properties=None,
    merge_distance_m=0.0,
):
    if (
        crs is None
        or transform.is_identity
        or abs(transform.a * transform.e - transform.b * transform.d) == 0
    ):
        raise ValueError("Real CRS and nondegenerate affine transform required; no invented GPS")
    if (
        min_area_m2 < 0
        or buffer_m < 0
        or merge_distance_m < 0
        or not np.isfinite([min_area_m2, buffer_m, merge_distance_m]).all()
    ):
        raise ValueError("Area and treatment buffer must be finite and nonnegative")
    valid = np.asarray(valid, bool)
    print("Polygonizing valid imagery footprint", flush=True)
    support_native = polygonize(valid.astype("uint8"), transform, valid)
    if support_native.is_empty:
        raise ValueError("No valid pixels to polygonize")
    metric_crs = local_metric_crs(support_native, crs)
    to_metric = Transformer.from_crs(crs, metric_crs, always_xy=True).transform
    to_wgs = Transformer.from_crs(metric_crs, 4326, always_xy=True).transform
    support = project(to_metric, support_native)
    if boundary:
        support = support.intersection(read_geojson(boundary, metric_crs))
    if exclusions:
        support = support.difference(read_geojson(exclusions, metric_crs))
    print("Polygonizing predicted connected regions", flush=True)
    predicted = project(
        to_metric, polygonize((np.asarray(mask) == 1).astype("uint8"), transform, valid, dissolve=False)
    )
    selected = [make_valid(p) for p in polygons(predicted) if p.area >= min_area_m2]
    print(f"Keeping {len(selected)} components after metric area filtering", flush=True)
    treatment = unary_union([p.buffer(buffer_m) if buffer_m else p for p in selected])
    if merge_distance_m and not treatment.is_empty:
        # Explicit metric morphological closing. Adds connecting area and can
        # alter boundaries; always clip again to coverage and exclusions.
        radius = merge_distance_m / 2
        treatment = treatment.buffer(radius).buffer(-radius)
    treatment = treatment.intersection(support)
    treatment = unary_union(list(polygons(make_valid(treatment))))
    base = dict(properties or {})
    base.update(
        {
            "status": "CANDIDATE treatment zone; agronomist/operator review required",
            "min_component_area_m2": min_area_m2,
            "treatment_buffer_m": buffer_m,
            "merge_distance_m": merge_distance_m,
            "operator_approved": False,
        }
    )
    features = []
    for i, p in enumerate(polygons(treatment)):
        features.append(
            {
                "type": "Feature",
                "properties": dict(base, zone_id=i + 1, area_m2=p.area),
                "geometry": mapping(orient(project(to_wgs, p), sign=1.0)),
            }
        )
    summary = {
        "candidate_area_m2": treatment.area,
        "valid_eligible_field_area_m2": support.area,
        "candidate_share": treatment.area / support.area if support.area else None,
        "zone_count": len(features),
        "area_crs": metric_crs.to_string(),
        "min_component_area_m2": min_area_m2,
        "treatment_buffer_m": buffer_m,
        "merge_distance_m": merge_distance_m,
        "prediction_threshold": base.get("threshold"),
        "model_identifier": base.get("model_identifier"),
        "source_kind": base.get("source_kind", "model_prediction"),
        "area_method": "local WGS84 Lambert azimuthal equal-area projection",
        "denominator": "valid imagery intersect field boundary minus no-treatment zones",
        "raw_valid_field_area_m2": project(to_metric, support_native).area,
    }
    return {"type": "FeatureCollection", "features": features}, summary


@hosted_job
def export_zones(
    mask_path,
    output,
    probability_path=None,
    threshold=None,
    min_area_m2=0.0,
    buffer_m=0.0,
    boundary=None,
    exclusions=None,
    prediction_metadata=None,
    merge_distance_m=0.0,
):
    metadata = dict(prediction_metadata or {})
    with rasterio.open(mask_path) as src:
        if src.crs is None:
            raise ValueError("Input is not georeferenced: only pixel-space output is permitted")
        mask = src.read(1)
        valid = (src.read_masks(1) > 0) & np.isin(mask, [0, 1])
        if probability_path:
            if threshold is None or not 0 <= threshold <= 1:
                raise ValueError("Probability rethresholding needs a threshold in [0,1]")
            with rasterio.open(probability_path) as pr:
                if pr.crs != src.crs or pr.transform != src.transform or pr.shape != src.shape:
                    raise ValueError("Probability and mask spatial alignment mismatch")
                probabilities = pr.read(1)
                valid &= (pr.read_masks(1) > 0) & np.isfinite(probabilities)
                mask = (probabilities >= threshold).astype("uint8")
            metadata["threshold"] = threshold
        elif threshold is not None and metadata.get("threshold") != threshold:
            raise ValueError("Cannot change threshold without the probability raster")
        props = {
            k: metadata.get(k)
            for k in ("source", "model_identifier", "threshold", "source_kind", "synthetic")
        }
        props["mask_source"] = str(Path(mask_path).resolve())
        collection, summary = generate_zones(
            mask,
            valid,
            src.transform,
            src.crs,
            min_area_m2,
            buffer_m,
            boundary,
            exclusions,
            props,
            merge_distance_m,
        )
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(collection, allow_nan=False))
    output.with_suffix(".summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False))
    return collection, summary
