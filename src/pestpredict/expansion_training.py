"""Field-held-out expansion training and fixed operating-point evaluation."""

from __future__ import annotations
import json
import random
import time
import resource
from pathlib import Path
import numpy as np
import torch
from torch.utils.data import DataLoader, WeightedRandomSampler
from .expansion_data import ExpansionTiles, read_expansion, center_crop, validate_field_splits
from .expansion_models import PretrainedUNet, load_research_checkpoint
from .models import UNet, select_device
from .multidata import fingerprint
from .multitraining import predict_classes, semantic_summary
from .metrics import confusion, summarize
from .training import segmentation_loss


def complete_metrics(binary, semantic, crop_fp, crop_pixels):
    result = summarize(binary)
    tn, fp, fn, tp = np.asarray(binary).ravel().tolist()
    result["false_positive_rate"] = fp / (tn + fp) if tn + fp else None
    result["false_negative_rate"] = fn / (tp + fn) if tp + fn else None
    result["crop_pixels_predicted_weed"] = crop_fp
    result["crop_to_weed_false_positive_rate"] = crop_fp / crop_pixels if crop_pixels else None
    result["semantic"] = semantic_summary(semantic)
    return result


@torch.inference_mode()
def evaluate_rows(model, rows, device, cached=None, central=False, save=None):
    groups = {}
    scenes = []
    started = time.monotonic()
    for n, row in enumerate(rows):
        x, y = cached[n] if cached is not None else read_expansion(row)
        if central and cached is None:
            x, y = center_crop(x, y)
        valid = y != 255
        p = predict_classes(model, x, valid, device, batch_size=8)
        prediction = p[2] >= 0.5
        binary = confusion(y == 2, prediction, valid)
        arg = np.nan_to_num(p, nan=-1).argmax(0)
        semantic = np.bincount(3 * y[valid].astype(int) + arg[valid], minlength=9).reshape(3, 3)
        cf = int(((y == 1) & prediction & valid).sum())
        cp = int((y == 1).sum())
        group = row["field_group"]
        if group not in groups:
            groups[group] = [np.zeros((2, 2), np.int64), np.zeros((3, 3), np.int64), 0, 0, 0, row["source"]]
        g = groups[group]
        g[0] += binary
        g[1] += semantic
        g[2] += cf
        g[3] += cp
        g[4] += 1
        scenes.append(
            dict(
                source=row["source"],
                id=row["id"],
                field_group=group,
                **complete_metrics(binary, semantic, cf, cp),
            )
        )
        if save and n in (0, len(rows) // 2, len(rows) - 1):
            dest = Path(save)
            dest.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(dest / f"{row['source']}_{row['id']}.npz", rgb=x, target=y, probability=p)
    fields = {k: dict(source=g[5], images=g[4], **complete_metrics(*g[:4])) for k, g in groups.items()}
    return dict(
        fields=fields,
        scenes=scenes,
        macro_field_weed_f1=float(np.mean([f["f1"] or 0 for f in fields.values()])),
        macro_field_crop_false_positive_rate=float(
            np.mean([f["crop_to_weed_false_positive_rate"] or 0 for f in fields.values()])
        ),
        seconds=time.monotonic() - started,
        threshold=0.5,
        scope="central native1024 validation crops" if central else "full native images",
        interval="Not estimated: too few independent fields; images/pixels are not farm replicates.",
    )


def validate_training_contract(cfg, manifest):
    if cfg["architecture"] not in ("unet", "resnet18_unet"):
        raise ValueError("Unsupported research architecture")
    expected = "dtype_max" if cfg["architecture"] == "unet" else "dtype_max_then_imagenet_in_model"
    if cfg.get("normalization") != expected:
        raise ValueError("Architecture and scientific normalization disagree")
    if (cfg["in_channels"], cfg["num_classes"], cfg["base_channels"]) != (3, 3, 24):
        raise ValueError("Frozen RGB/class/width contract changed")
    if (cfg["patch_size"], cfg["overlap"], cfg["threshold"]) != (256, 64, 0.5):
        raise ValueError("Frozen inference protocol changed")
    if cfg["bands"] != ["R", "G", "B"] or manifest["patch_size"] != 256:
        raise ValueError("Prepared RGB patch contract mismatch")
    protocol = json.loads(Path("research/expansion/protocol.json").read_text())
    if manifest["protocol_sha256"] != fingerprint("research/expansion/protocol.json"):
        raise ValueError("Prepared data refer to a different protocol")
    if cfg["source_sampling_weights"] != protocol["source_sampling_weights"]:
        raise ValueError("Source sampling differs from the frozen protocol")
    if set(cfg["source_sampling_weights"]) != {t["source"] for t in manifest["tiles"]}:
        raise ValueError("Sampling sources and prepared sources disagree")


def train_expansion(cfg, manifest_path="data/processed/expansion-v1/manifest.json"):
    out = Path(cfg["output"])
    if out.exists():
        raise FileExistsError("Never overwrite an experiment")
    manifest = json.loads(Path(manifest_path).read_text())
    validate_field_splits(manifest["scenes"])
    validate_training_contract(cfg, manifest)
    out.mkdir(parents=True)
    seed = cfg["seed"]
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(4)
    device = select_device(cfg.get("device", "auto"))
    dataset = ExpansionTiles(manifest, cfg.get("strong_augmentation", False))
    sampler = WeightedRandomSampler(
        dataset.sampling_weights(cfg["source_sampling_weights"]),
        cfg["samples_per_epoch"],
        True,
        generator=torch.Generator().manual_seed(seed),
    )
    loader = DataLoader(dataset, batch_size=cfg["batch_size"], sampler=sampler, num_workers=0)
    validation = [r for r in manifest["scenes"] if r["split"] == "val"]
    cache = [center_crop(*read_expansion(r)) for r in validation]
    model = UNet(3, 3, 24) if cfg["architecture"] == "unet" else PretrainedUNet(cfg["encoder_weights"])
    model.to(device)
    counts = np.zeros(3, float)
    for source, mass in cfg["source_sampling_weights"].items():
        pixels = np.sum([t["class_pixels"] for t in dataset.entries if t["source"] == source], axis=0)
        counts += mass * pixels / pixels.sum()
    weights = 1 / np.sqrt(counts)
    weights /= weights.mean()
    weight_tensor = torch.tensor(weights, dtype=torch.float32, device=device)
    if cfg["architecture"] == "unet":
        params = model.parameters()
    else:
        params = [
            {"params": model.encoder.parameters(), "lr": cfg["encoder_learning_rate"]},
            {
                "params": [p for n, p in model.named_parameters() if not n.startswith("encoder.")],
                "lr": cfg["learning_rate"],
            },
        ]
    optimizer = torch.optim.AdamW(params, lr=cfg["learning_rate"], weight_decay=0.0001)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, cfg["epochs"], eta_min=0.00001)
    provenance = dict(
        manifest_sha256=fingerprint(manifest_path),
        protocol_sha256=fingerprint("research/expansion/protocol.json"),
        training_ids=[r["source"] + "/" + r["id"] for r in manifest["scenes"] if r["split"] == "train"],
        validation_ids=[r["source"] + "/" + r["id"] for r in validation],
        field_groups={
            s: sorted({r["field_group"] for r in manifest["scenes"] if r["split"] == s})
            for s in ["train", "val", "test"]
        },
        class_weights=weights.tolist(),
        encoder_sha256=fingerprint(cfg["encoder_weights"]) if cfg.get("encoder_weights") else None,
        torch_version=str(torch.__version__),
        device=str(device),
        selection="Maximum macro field weedF1 on independent LCAS validation fields, central1024 crops; threshold0.5. Test not consulted.",
    )
    (out / "config.json").write_text(json.dumps(cfg, indent=2))
    (out / "provenance.json").write_text(json.dumps(provenance, indent=2))
    history = []
    best = -1
    stale = 0
    start = time.monotonic()
    for epoch in range(1, cfg["epochs"] + 1):
        before = time.monotonic()
        model.train()
        losses = []
        for x, y in loader:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad(set_to_none=True)
            loss = segmentation_loss(model(x), y, weight_tensor, 0.5)
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite training loss")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5)
            optimizer.step()
            losses.append(loss.item())
        training_seconds = time.monotonic() - before
        score = evaluate_rows(model, validation, device, cached=cache, central=True)
        row = dict(
            epoch=epoch,
            train_loss=float(np.mean(losses)),
            validation_score=score["macro_field_weed_f1"],
            crop_false_positive_rate=score["macro_field_crop_false_positive_rate"],
            fields=score["fields"],
            training_seconds=training_seconds,
            validation_seconds=score["seconds"],
            lr=[g["lr"] for g in optimizer.param_groups],
        )
        history.append(row)
        (out / "history.json").write_text(json.dumps(history, indent=2))
        print(json.dumps(row), flush=True)
        if row["validation_score"] > best + 0.0001:
            best = row["validation_score"]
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
        seconds=time.monotonic() - start,
        training_seconds=sum(r["training_seconds"] for r in history),
        validation_seconds=sum(r["validation_seconds"] for r in history),
        checkpoint_sha256=fingerprint(out / "best.pt"),
        parameters=sum(p.numel() for p in model.parameters()),
        peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        mps_driver_allocated_bytes=torch.mps.driver_allocated_memory() if device.type == "mps" else None,
    )
    (out / "run.json").write_text(json.dumps(report, indent=2))
    return report


def validate_checkpoint_holdout(info, rows):
    provenance = info.get("provenance", {})
    trained = set(provenance.get("training_ids", []))
    trained.update(provenance.get("all_training_ids", []))
    trained.update("weedsgalore/" + ident for ident in provenance.get("scenes", {}).get("train", []))
    if trained & {r["source"] + "/" + r["id"] for r in rows}:
        raise ValueError("Checkpoint has seen heldout images")
    fields = set(provenance.get("field_groups", {}).get("train", []))
    if fields & {r["field_group"] for r in rows}:
        raise ValueError("Checkpoint has seen the heldout physical field/site")


def require_test_lock(checkpoint, manifest_path):
    path = Path("research/expansion/locked_models.json")
    if not path.exists():
        raise ValueError("Freeze validation selection and model hashes before final testing")
    lock = json.loads(path.read_text())
    if lock["manifest_sha256"] != fingerprint(manifest_path):
        raise ValueError("Test manifest differs from the locked study")
    if lock["protocol_sha256"] != fingerprint("research/expansion/protocol.json"):
        raise ValueError("Test protocol changed after selection")
    models = list(lock["models"].values())
    extra = Path("research/expansion/additional_locked_models.json")
    if extra.exists():
        models.extend(json.loads(extra.read_text())["models"].values())
    if fingerprint(checkpoint) not in {r["sha256"] for r in models}:
        raise ValueError("Checkpoint is absent from the frozen comparison")


def locked_comparison_choice(lock, names):
    """Reporting must honor crop-constrained selection, not just the largest F1."""
    chosen = lock["validation_selected_candidate"]
    if chosen is not None:
        if chosen not in names or chosen not in lock["eligible_candidates"]:
            raise ValueError("Locked candidate is absent or fails its recorded eligibility")
        return chosen
    return max(
        [name for name in names if name in ("B", "C", "D")],
        key=lambda name: lock["validation"][name]["weed_f1"],
    )


def evaluate_checkpoint(
    checkpoint, split, out, manifest_path="data/processed/expansion-v1/manifest.json", central=False
):
    out = Path(out)
    if out.exists():
        raise FileExistsError("Evaluation already exists; do not tune/re-score test")
    manifest = json.loads(Path(manifest_path).read_text())
    validate_field_splits(manifest["scenes"])
    rows = [r for r in manifest["scenes"] if r["split"] == split]
    if not rows:
        raise ValueError("Requested heldout split is empty")
    torch.set_num_threads(4)
    device = select_device("auto")
    model, info = load_research_checkpoint(checkpoint, device)
    validate_checkpoint_holdout(info, rows)
    if split == "test":
        require_test_lock(checkpoint, manifest_path)
    out.mkdir(parents=True)
    result = evaluate_rows(model, rows, device, central=central, save=out / "examples")
    result.update(
        checkpoint_sha256=fingerprint(checkpoint),
        checkpoint_epoch=info["epoch"],
        device=str(device),
        manifest_sha256=fingerprint(manifest_path),
        split=split,
    )
    (out / "metrics.json").write_text(json.dumps(result, indent=2, allow_nan=False))
    return result
