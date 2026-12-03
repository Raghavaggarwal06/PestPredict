import argparse
from pestpredict.visualization import quality_check

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Visualize prepared images and aligned ground-truth masks")
    p.add_argument("--data", required=True)
    p.add_argument("--output", default="results/quality")
    p.add_argument("--count", type=int, default=6)
    a = p.parse_args()
    quality_check(a.data, a.output, a.count)
