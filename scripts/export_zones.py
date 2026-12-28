import argparse
import json
from pestpredict.geospatial import export_zones

if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description="Export CANDIDATE treatment zones, never equipment spraying instructions"
    )
    p.add_argument("--mask", required=True)
    p.add_argument("--output", required=True)
    p.add_argument(
        "--prediction-metadata", help="prediction.json supplies source, model identifier, and threshold"
    )
    p.add_argument("--probability", help="Probability GeoTIFF for rethresholding")
    p.add_argument("--threshold", type=float)
    p.add_argument("--min-area-m2", type=float, default=0.0)
    p.add_argument("--buffer-m", type=float, default=0.0)
    p.add_argument("--merge-distance-m", type=float, default=0.0, help="Metric closing gap; default zero")
    p.add_argument("--boundary", help="Field polygon RFC7946 WGS84 GeoJSON")
    p.add_argument("--exclude", help="No-treatment polygons RFC7946 WGS84 GeoJSON")
    a = p.parse_args()
    metadata = json.load(open(a.prediction_metadata)) if a.prediction_metadata else None
    _, summary = export_zones(
        a.mask,
        a.output,
        a.probability,
        a.threshold,
        a.min_area_m2,
        a.buffer_m,
        a.boundary,
        a.exclude,
        metadata,
        merge_distance_m=a.merge_distance_m,
    )
    print(json.dumps(summary, indent=2))
