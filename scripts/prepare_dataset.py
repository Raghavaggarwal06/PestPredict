import argparse
from pestpredict.datasets import prepare
from pestpredict.visualization import quality_check

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Prepare WeedsGalore preserving official spatial splits")
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--patch-size", type=int, default=256)
    p.add_argument("--bands", nargs="+", choices=["R", "G", "B", "NIR", "RE"], default=["R", "G", "B"])
    p.add_argument("--qa-output", default="results/quality")
    a = p.parse_args()
    m = prepare(a.input, a.output, a.patch_size, tuple(a.bands))
    quality_check(a.output, a.qa_output)
    print(f"Prepared {len(m['tiles'])} tiles from {sum(map(len, m['scenes'].values()))} scenes")
