import argparse
import yaml
from pestpredict.training import train

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Train U-Net on real spatially separated imagery")
    p.add_argument("--data", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--config", default="configs/baseline.yaml")
    p.add_argument("--device", choices=["auto", "mps", "cpu"])
    p.add_argument("--epochs", type=int)
    a = p.parse_args()
    cfg = yaml.safe_load(open(a.config))
    if a.device:
        cfg["device"] = a.device
    if a.epochs:
        cfg["epochs"] = a.epochs
    print(train(a.data, a.output, cfg))
