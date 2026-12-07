import argparse
import json
from pestpredict.inference import predict_raster

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Automatic tiled field inference; no positive/negative clicks")
    p.add_argument("--input", required=True)
    p.add_argument("--checkpoint", required=True)
    p.add_argument("--output", required=True)
    p.add_argument(
        "--bands", nargs="+", type=int, default=[1, 2, 3], help="1-based input bands, in checkpoint order"
    )
    p.add_argument("--band-names", nargs="+", help="Verified band semantics, e.g. R G B or R G B NIR RE")
    p.add_argument(
        "--scale",
        nargs="+",
        type=float,
        help="Divisors: one or one per band; required for floating-point input",
    )
    p.add_argument("--threshold", type=float)
    p.add_argument("--patch-size", type=int)
    p.add_argument("--overlap", type=int)
    p.add_argument("--device", choices=["auto", "mps", "cuda", "cpu"], default="auto")
    p.add_argument(
        "--keep-black", action="store_true", help="Keep valid all-zero pixels; alpha/nodata still excluded"
    )
    p.add_argument(
        "--invalid-value",
        type=float,
        help="Exclude pixels whose selected bands ALL equal this value; e.g. verified white fill=255",
    )
    a = p.parse_args()
    scale = a.scale[0] if a.scale and len(a.scale) == 1 else a.scale
    result = predict_raster(
        a.input,
        a.checkpoint,
        a.output,
        a.bands,
        a.band_names,
        scale,
        a.threshold,
        a.patch_size,
        a.overlap,
        a.device,
        False if a.keep_black else None,
        a.invalid_value,
    )
    print(json.dumps(result, indent=2))
