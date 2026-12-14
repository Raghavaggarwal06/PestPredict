"""Measure larger-context training feasibility on the available local device."""

import sys
import json
import time
import resource
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import torch
from pestpredict.expansion_models import PretrainedUNet
from pestpredict.models import select_device

torch.set_num_threads(4)
device = select_device()
rows = []
for size, batch in [(256, 8), (512, 8)]:
    model = PretrainedUNet("data/raw/resnet18-f37072fd.pth").to(device).train()
    opt = torch.optim.AdamW(model.parameters(), lr=0.001)
    x = torch.rand(batch, 3, size, size, device=device)
    y = torch.randint(0, 3, (batch, size, size), device=device)
    start = time.monotonic()
    for _ in range(5):
        opt.zero_grad(set_to_none=True)
        loss = torch.nn.functional.cross_entropy(model(x), y)
        loss.backward()
        opt.step()
        loss.item()
    row = dict(
        size=size,
        batch=batch,
        seconds_per_update=(time.monotonic() - start) / 5,
        peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        mps_driver_bytes=torch.mps.driver_allocated_memory() if device.type == "mps" else None,
    )
    rows.append(row)
    print(json.dumps(row), flush=True)
    del model, opt, x, y
    if device.type == "mps":
        torch.mps.empty_cache()
Path("research/improvement/context_throughput.json").write_text(
    json.dumps(
        {
            "device": str(device),
            "scope": "Syntheticengineeringbenchmarkonly;5updatesincludingwarmup,not accuracy",
            "measurements": rows,
        },
        indent=2,
    )
)
