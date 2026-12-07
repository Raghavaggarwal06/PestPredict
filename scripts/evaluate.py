import argparse
from pestpredict.evaluation import evaluate

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Evaluate all held-out scenes, excluding ignore/nodata")
    p.add_argument("--data", required=True)
    p.add_argument("--checkpoint", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--raw-root")
    p.add_argument("--split", choices=["val", "test"], default="test")
    p.add_argument("--threshold", type=float, help="Prespecify or select on validation only")
    p.add_argument("--device", choices=["auto", "mps", "cuda", "cpu"], default="auto")
    a = p.parse_args()
    print(evaluate(a.data, a.checkpoint, a.output, a.split, a.raw_root, a.threshold, a.device)["model"])
