from pathlib import Path
import numpy as np

from .preprocessing import display_rgb, IGNORE


def overlay(rgb, prediction, valid=None):
    result = rgb.copy()
    selected = prediction.astype(bool)
    if valid is not None:
        selected &= valid
    result[selected] = 0.55 * result[selected] + 0.45 * np.array([1.0, 0.1, 0.2])
    return np.uint8(np.clip(result, 0, 1) * 255)


def comparison(image, truth, probability, path, threshold=0.5, title=""):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    valid = truth != IGNORE
    rgb = display_rgb(image, valid)
    colors = np.array([[0.45, 0.3, 0.18], [0.1, 0.7, 0.25], [1.0, 0.15, 0.2]])
    labels = colors[np.minimum(truth, 2)]
    labels[~valid] = [0.3, 0.3, 0.3]
    predicted = probability >= threshold
    errors = np.zeros_like(rgb)
    errors[valid & predicted & (truth == 2)] = [0, 1, 0]
    errors[valid & predicted & (truth != 2)] = [1, 0.2, 0]
    errors[valid & ~predicted & (truth == 2)] = [0, 0.5, 1]
    fig, axes = plt.subplots(1, 4, figsize=(16, 4))
    for ax, im, label in zip(
        axes,
        [rgb, labels, overlay(rgb, predicted, valid), errors],
        [
            "Original (display stretch)",
            "Ground truth: brown=bg green=crop red=weed",
            f"Predicted weed p≥{threshold:.2f}",
            "TP green · FP orange · FN blue",
        ],
    ):
        ax.imshow(im)
        ax.set_title(label, fontsize=9)
        ax.axis("off")
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def quality_check(prepared, output, count=6):
    import json

    folder, out = Path(prepared), Path(output)
    out.mkdir(parents=True, exist_ok=True)
    m = json.loads((folder / "manifest.json").read_text())
    entries = m["tiles"]
    # Fixed evenly spaced examples spanning the full manifest, no model-based cherry-picking.
    for idx in np.linspace(0, len(entries) - 1, min(count, len(entries)), dtype=int):
        entry = entries[idx]
        with np.load(folder / entry["file"]) as d:
            comparison(
                d["image"],
                d["mask"],
                (d["mask"] == 2).astype(float),
                out / f"quality_{idx}.png",
                title=f"Alignment check: {entry['split']} / {entry['scene']}",
            )


def training_curve(history, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 4))
    for name in ("train_loss", "val_loss"):
        ax.plot([r["epoch"] for r in history], [r[name] for r in history], label=name)
    ax.set(xlabel="Epoch", ylabel="Weighted CE + weed Dice loss")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
