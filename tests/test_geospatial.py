import json
import numpy as np
import pytest
from rasterio.transform import from_origin, Affine
from pyproj import Transformer
from shapely.geometry import box, shape, mapping

from pestpredict.geospatial import polygonize, generate_zones, project


def test_exact_raster_to_ground_coordinates_and_area():
    affine = from_origin(500000, 4400000, 2, 3)
    mask = np.zeros((4, 5), np.uint8)
    mask[1:3, 2:4] = 1
    g = polygonize(mask, affine)
    assert g.bounds == (500004, 4399991, 500008, 4399997)
    assert g.area == 24
    # Rotated raster: determinant, not simply a*e, gives pixel area.
    rot = Affine(2, 1, 100, 0.5, -3, 200)
    assert polygonize(mask, rot).area == pytest.approx(4 * abs(rot.a * rot.e - rot.b * rot.d))


def test_metric_area_geojson_wgs84_and_nodata():
    affine = from_origin(500000, 4400000, 2, 2)
    mask = np.ones((5, 5), np.uint8)
    valid = np.ones((5, 5), bool)
    valid[0, 0] = False
    collection, s = generate_zones(mask, valid, affine, "EPSG:32616")
    assert s["candidate_area_m2"] == pytest.approx(96, rel=0.002)
    assert s["candidate_share"] == pytest.approx(1)
    feature = collection["features"][0]
    assert feature["properties"]["area_m2"] == pytest.approx(96, rel=0.002)
    geom = shape(feature["geometry"])
    assert -180 < geom.centroid.x < 180 and -90 < geom.centroid.y < 90
    assert geom.centroid.x == pytest.approx(-87, abs=0.001)
    assert "crs" not in collection


def test_geographic_degrees_are_not_square_meters():
    t = from_origin(-86, 40, 0.00001, 0.00001)
    _, s = generate_zones(np.ones((2, 2), np.uint8), np.ones((2, 2), bool), t, "EPSG:4326")
    assert 3 < s["candidate_area_m2"] < 4.5


def test_feet_projected_input_converted_to_meters():
    t = from_origin(1000000, 200000, 10, 10)
    _, s = generate_zones(np.ones((1, 1), np.uint8), np.ones((1, 1), bool), t, "EPSG:2263")
    assert s["candidate_area_m2"] == pytest.approx(9.29, rel=0.01)


def test_filter_buffer_boundary_exclusions(tmp_path):
    t = from_origin(500000, 4400000, 1, 1)
    mask = np.zeros((10, 10), np.uint8)
    mask[2:4, 2:4] = 1
    mask[6, 6] = 1
    valid = np.ones((10, 10), bool)
    to_wgs = Transformer.from_crs(32616, 4326, always_xy=True).transform
    boundary = project(to_wgs, box(500000, 4399990, 500005, 4400000))
    exclusion = project(to_wgs, box(500000, 4399990, 500003, 4400000))
    for name, g in [("boundary", boundary), ("exclude", exclusion)]:
        (tmp_path / f"{name}.geojson").write_text(json.dumps(mapping(g)))
    coll, s = generate_zones(
        mask,
        valid,
        t,
        32616,
        min_area_m2=2,
        buffer_m=1,
        boundary=tmp_path / "boundary.geojson",
        exclusions=tmp_path / "exclude.geojson",
    )
    assert s["zone_count"] == 1
    assert s["valid_eligible_field_area_m2"] == pytest.approx(20, rel=0.002)
    assert 0 < s["candidate_area_m2"] < s["valid_eligible_field_area_m2"]
    to_native = Transformer.from_crs(4326, 32616, always_xy=True).transform
    geom = project(to_native, shape(coll["features"][0]["geometry"]))
    assert geom.bounds[0] >= 500003 - 1e-5 and geom.bounds[2] <= 500005 + 1e-5


def test_empty_and_missing_spatial_metadata():
    t = from_origin(500000, 4400000, 1, 1)
    coll, s = generate_zones(np.zeros((2, 2), np.uint8), np.ones((2, 2), bool), t, 32616)
    assert not coll["features"] and s["candidate_area_m2"] == 0
    with pytest.raises(ValueError, match="Real CRS"):
        generate_zones(np.ones((2, 2)), np.ones((2, 2), bool), t, None)
    with pytest.raises(ValueError, match="Real CRS"):
        generate_zones(np.ones((2, 2)), np.ones((2, 2), bool), Affine.identity(), 4326)
    with pytest.raises(ValueError):
        generate_zones(np.ones((2, 2)), np.zeros((2, 2), bool), t, 32616)
