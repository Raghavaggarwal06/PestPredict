"""Label-only follow-up experiments; no private data or test-driven selection."""

from __future__ import annotations
import json
import random
import resource
import time
from pathlib import Path
import numpy as np
import torch
from torch.utils.data import DataLoader, WeightedRandomSampler
from .expansion_models import PretrainedUNet
from .expansion_training import complete_metrics
from .improvement_data import SceneCrops, read_source, resize_pair, scale_factor, validate_manifest
from .metrics import confusion
from .models import select_device
from .multidata import fingerprint
from .multitraining import predict_classes


def partial_loss(logits, target, weights=None):
    """Target3 supervises p(background)+p(crop), never either class separately."""
    valid = target != 255
    if not valid.any():
        return logits.sum() * 0
    logp = logits.log_softmax(1)
    safe = target.clamp(0, 2)
    loss = -logp.gather(1, safe[:, None]).squeeze(1)
    loss = torch.where(target == 3, -torch.logsumexp(logp[:, :2], 1), loss)
    weight = torch.ones_like(loss) if weights is None else weights[safe]
    weight = torch.where(target == 3, torch.ones_like(weight), weight)
    ce = (loss[valid] * weight[valid]).sum() / weight[valid].sum()
    prob = logp[:, 2].exp()[valid]
    truth = (target[valid] == 2).float()
    dice = 1 - (2 * (prob * truth).sum() + 1) / (prob.sum() + truth.sum() + 1)
    return ce + 0.5 * dice


def restore_probabilities(p, shape):
    h, w = shape
    if p.shape[1:] != shape:
        import cv2

        p = cv2.resize(p.transpose(1, 2, 0), (w, h), interpolation=cv2.INTER_LINEAR).transpose(2, 0, 1)
    p = np.maximum(p, 0)
    return p / np.maximum(p.sum(0, keepdims=True), 1e-12)


@torch.inference_mode()
def predict_policy(model, x, row, device, size=256, policy="native"):
    if policy not in ("native", "gsd", "gsd_flip"):
        raise ValueError("Unknown frozen policy")
    factor = scale_factor(row, policy != "native")
    scaled, _ = resize_pair(x, np.zeros(x.shape[1:], np.uint8), factor)
    valid = np.ones(scaled.shape[1:], bool)  # annotation void is NOT physical nodata
    p = predict_classes(model, scaled, valid, device, size, size // 4, 8)
    if policy == "gsd_flip":
        mirrored = np.ascontiguousarray(scaled[:, :, ::-1])
        p = (p + predict_classes(model, mirrored, valid, device, size, size // 4, 8)[:, :, ::-1]) / 2
    return restore_probabilities(p, x.shape[1:])


@torch.inference_mode()
def evaluate(model, rows, device, size=256, policy="native", cache=None, predictor=None):
    groups = {}
    scenes = []
    start = time.monotonic()
    for i, row in enumerate(rows):
        x, y = read_source(row) if cache is None else cache[i]
        p = predict_policy(model, x, row, device, size, policy) if predictor is None else predictor(x, row)
        pred = p[2] >= 0.5
        valid = y != 255
        binary = confusion(y == 2, pred, valid)
        semantic_valid = valid & (y != 3)
        semantic = np.bincount(
            3 * y[semantic_valid].astype(int) + p.argmax(0)[semantic_valid], minlength=9
        ).reshape(3, 3)
        cf = int(((y == 1) & pred).sum())
        cp = int((y == 1).sum())
        group = row["source"]
        if group not in groups:
            groups[group] = [np.zeros((2, 2), np.int64), np.zeros((3, 3), np.int64), 0, 0, 0]
        g = groups[group]
        g[0] += binary
        g[1] += semantic
        g[2] += cf
        g[3] += cp
        g[4] += 1
        metrics = complete_metrics(binary, semantic, cf, cp)
        if row.get("task") == "binary_weed_nonweed":
            metrics["semantic"] = None
        scenes.append(
            dict(
                source=group,
                id=row["id"],
                date=row.get("date"),
                crop_present=None if row.get("task") == "binary_weed_nonweed" else bool(cp),
                **metrics,
            )
        )
    sources = {}
    for key, g in groups.items():
        metric = complete_metrics(*g[:4])
        if key == "cofly":
            metric["semantic"] = None
        sources[key] = dict(images=g[4], **metric)
    return dict(
        by_source=sources,
        scenes=scenes,
        macro_source_weed_f1=float(np.mean([g["f1"] or 0 for g in sources.values()])),
        seconds=time.monotonic() - start,
        policy=policy,
        patch_size=size,
        threshold=0.5,
        scope="Full native expert label grids; no center-only scoring",
    )


def train(cfg, manifest_path):
    out = Path(cfg["output"])
    if out.exists():
        raise FileExistsError("Never overwrite experiment")
    manifest = json.loads(Path(manifest_path).read_text())
    if manifest["protocol_sha256"] != fingerprint("research/improvement/protocol.json"):
        raise ValueError("Protocol changed after data freeze")
    rows = validate_manifest(manifest["records"])
    random.seed(cfg["seed"])
    np.random.seed(cfg["seed"])
    torch.manual_seed(cfg["seed"])
    torch.set_num_threads(4)
    device = select_device("auto")
    dataset = SceneCrops(rows, cfg["patch_size"], cfg["canonical"])
    sampler = WeightedRandomSampler(
        dataset.weights(cfg["source_sampling_weights"]),
        cfg["samples_per_epoch"],
        True,
        generator=torch.Generator().manual_seed(cfg["seed"]),
    )
    loader = DataLoader(dataset, batch_size=cfg["batch_size"], sampler=sampler, num_workers=0)
    validation = [r for r in rows if r["split"] == "val"]
    cache = [read_source(r) for r in validation]
    model = PretrainedUNet(cfg["encoder_weights"]).to(device)
    # Estimate semantic class frequencies from verified semantic pixels only.
    counts = np.zeros(3)
    for source, mass in cfg["source_sampling_weights"].items():
        if source == "cofly":
            continue  # Positive-only semantic counts cannot estimate crop/soil/weed frequencies.
        source_counts = sum(
            (
                np.bincount(y[y < 3], minlength=3)
                for r, (_, y) in zip(dataset.records, dataset.cache)
                if r["source"] == source
            ),
            np.zeros(3),
        )
        if source_counts.sum():
            counts += mass * source_counts / source_counts.sum()
    weights = 1 / np.sqrt(np.maximum(counts, 1e-6))
    weights /= weights.mean()
    wt = torch.tensor(weights, dtype=torch.float32, device=device)
    optimizer = torch.optim.AdamW(
        [
            {"params": model.encoder.parameters(), "lr": 0.0001},
            {"params": [p for n, p in model.named_parameters() if not n.startswith("encoder.")], "lr": 0.001},
        ],
        weight_decay=0.0001,
    )
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, cfg["epochs"], eta_min=0.00001)
    provenance = dict(
        manifest_sha256=fingerprint(manifest_path),
        protocol_sha256=manifest["protocol_sha256"],
        encoder_sha256=fingerprint(cfg["encoder_weights"]),
        training_ids=[r["source"] + "/" + r["id"] for r in rows if r["split"] == "train"],
        validation_ids=[r["source"] + "/" + r["id"] for r in validation],
        class_weights=weights.tolist(),
        device=str(device),
        torch_version=str(torch.__version__),
        selection="Maximum full-image validation macro source F1; primary threshold0.5; test excluded",
    )
    out.mkdir(parents=True)
    (out / "config.json").write_text(json.dumps(cfg, indent=2))
    (out / "provenance.json").write_text(json.dumps(provenance, indent=2))
    history = []
    best = -1
    stale = 0
    started = time.monotonic()
    for epoch in range(1, cfg["epochs"] + 1):
        before = time.monotonic()
        model.train()
        losses = []
        for x, y in loader:
            optimizer.zero_grad(set_to_none=True)
            loss = partial_loss(model(x.to(device)), y.to(device), wt)
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite training loss")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5)
            optimizer.step()
            losses.append(loss.item())
        training_seconds = time.monotonic() - before
        score = evaluate(
            model, validation, device, cfg["patch_size"], "gsd" if cfg["canonical"] else "native", cache
        )
        record = dict(
            epoch=epoch,
            train_loss=float(np.mean(losses)),
            validation_score=score["macro_source_weed_f1"],
            sources=score["by_source"],
            training_seconds=training_seconds,
            validation_seconds=score["seconds"],
        )
        history.append(record)
        (out / "history.json").write_text(json.dumps(history, indent=2))
        print(json.dumps(record), flush=True)
        if record["validation_score"] > best + 0.0001:
            best = record["validation_score"]
            stale = 0
            state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            torch.save(
                dict(model=state, config=cfg, provenance=provenance, epoch=epoch, validation_score=best),
                out / "best.pt",
            )
        else:
            stale += 1
        scheduler.step()
        if stale >= cfg["patience"]:
            break
    report = dict(
        config=cfg,
        provenance=provenance,
        epochs_run=len(history),
        best_validation_score=best,
        seconds=time.monotonic() - started,
        training_seconds=sum(r["training_seconds"] for r in history),
        validation_seconds=sum(r["validation_seconds"] for r in history),
        checkpoint_sha256=fingerprint(out / "best.pt"),
        peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        mps_driver_bytes=torch.mps.driver_allocated_memory() if device.type == "mps" else None,
    )
    (out / "run.json").write_text(json.dumps(report, indent=2))
    return report
