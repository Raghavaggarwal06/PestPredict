"""Measure local throughput before authorizing long experiment budgets."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import json
import time
import platform
import resource
import torch
from pestpredict.models import UNet, select_device
from pestpredict.expansion_models import PretrainedUNet

torch.set_num_threads(4)
device = select_device("auto")
rows = []
for name, model in [
    ("unet", UNet(3, 3, 24)),
    ("resnet18_unet", PretrainedUNet("data/raw/resnet18-f37072fd.pth")),
]:
    model.to(device).train()
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.0003)
    x = torch.rand(8, 3, 256, 256, device=device)
    y = torch.randint(0, 3, (8, 256, 256), device=device)
    for _ in range(3):
        optimizer.zero_grad()
        torch.nn.functional.cross_entropy(model(x), y).backward()
        optimizer.step()
    if device.type == "mps":
        torch.mps.synchronize()
    start = time.monotonic()
    for _ in range(12):
        optimizer.zero_grad()
        torch.nn.functional.cross_entropy(model(x), y).backward()
        optimizer.step()
    if device.type == "mps":
        torch.mps.synchronize()
    row = {
        "architecture": name,
        "seconds_per_batch8": (time.monotonic() - start) / 12,
        "parameters": sum(p.numel() for p in model.parameters()),
        "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }
    if device.type == "mps":
        row["mps_driver_bytes"] = torch.mps.driver_allocated_memory()
    rows.append(row)
    print(json.dumps(row), flush=True)
    del model, optimizer, x, y
    if device.type == "mps":
        torch.mps.empty_cache()
result = {
    "device": str(device),
    "torch": str(torch.__version__),
    "platform": platform.platform(),
    "python": platform.python_version(),
    "benchmark": "Synthetic tensors for engineering timing only, never accuracy data. 3 warmups; 12 measured optimizer steps. Peak RSS cumulative process high water.",
    "measurements": rows,
}
Path("research/expansion/throughput.json").write_text(json.dumps(result, indent=2))
