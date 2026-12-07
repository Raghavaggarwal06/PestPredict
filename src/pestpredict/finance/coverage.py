"""Import candidate polygon area, never weed-pixel percentage. No coordinates in reports."""

from math import isfinite

from pyproj import Transformer
from shapely.errors import ShapelyError
from shapely.geometry import shape
from shapely.ops import unary_union

from pestpredict.geospatial import local_metric_crs, project
from .common import ACRE_M2, nonnegative, positive


def from_summary(summary):
    if not isinstance(summary, dict):
        raise ValueError("Area summary must be a JSON object")
    required = ("candidate_area_m2", "valid_eligible_field_area_m2", "area_method")
    if any(k not in summary for k in required):
        raise ValueError(
            "Import a PestPredict zone summary with candidate area, eligible area and area method"
        )
    candidate, field = summary[required[0]], summary[required[1]]
    nonnegative(candidate_area_m2=candidate)
    positive(valid_eligible_field_area_m2=field)
    if candidate > field * (1 + 1e-8):
        raise ValueError("Candidate area exceeds eligible mapped area")
    if not isinstance(summary["area_method"], str) or not summary["area_method"].strip():
        raise ValueError("Area method is required")
    # Whitelist: never export source paths, project names, coordinates or arbitrary properties.
    metadata = {
        k: summary[k]
        for k in (
            "treatment_buffer_m",
            "merge_distance_m",
            "min_component_area_m2",
            "prediction_threshold",
            "zone_count",
            "source_kind",
        )
        if (isinstance(summary.get(k), (int, float, bool)) and isfinite(summary[k]))
        or summary.get(k) in ("synthetic_reference", "model_prediction")
    }
    return {
        "field_acres": field / ACRE_M2,
        "treatment_acres": candidate / ACRE_M2,
        "coverage": min(1, candidate / field),
        "method": "imported candidate polygon summary",
        "area_method": summary["area_method"][:200],
        "metadata": metadata,
        "status": "Unvalidated candidate treatment area; operator/agronomist review required",
    }


def geojson_acres(data):
    if not isinstance(data, dict):
        raise ValueError("GeoJSON must be an object")
    if "crs" in data:
        raise ValueError("Only RFC 7946 WGS84 GeoJSON is supported")
    if data.get("type") == "FeatureCollection":
        features = data.get("features", [])
    elif data.get("type") == "Feature":
        features = [data]
    else:
        raise ValueError("Use a Feature or FeatureCollection of treatment polygons")
    if not isinstance(features, list):
        raise ValueError("GeoJSON features must be an array")
    if len(features) > 5000:
        raise ValueError("Import at most 5000 treatment polygons")
    items = []
    for feature in features:
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise ValueError("Every GeoJSON item must be a Feature")
        if not isinstance(feature.get("geometry"), dict):
            raise ValueError("Every feature needs a polygon geometry")
        try:
            geometry = shape(feature["geometry"])
        except (ValueError, TypeError, KeyError, AttributeError, ShapelyError) as error:
            raise ValueError("Invalid GeoJSON polygon geometry") from error
        if (
            geometry.geom_type not in ("Polygon", "MultiPolygon")
            or not geometry.is_valid
            or geometry.is_empty
        ):
            raise ValueError("Treatment geometry must contain valid polygons")
        b = geometry.bounds
        if not all(isfinite(v) for v in b) or not (-180 <= b[0] <= b[2] <= 180 and -90 <= b[1] <= b[3] <= 90):
            raise ValueError("Coordinates must be WGS84 longitude/latitude")
        items.append(geometry)
    if not items:
        return 0.0
    geometry = unary_union(items)  # Overlaps counted once, holes preserved.
    crs = local_metric_crs(geometry, 4326)
    return project(Transformer.from_crs(4326, crs, always_xy=True).transform, geometry).area / ACRE_M2
