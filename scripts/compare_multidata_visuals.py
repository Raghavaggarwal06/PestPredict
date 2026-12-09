"""Create local scientific image/label/prediction/error comparisons after evaluation."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from pestpredict.multidata import read_cofly_binary, read_record
from pestpredict.preprocessing import display_rgb

ROLES = ["A", "B", "C", "C2"]


def figure(rgb, truth, valid, probabilities, destination, title, binary=False):
    fig, axes = plt.subplots(2, 6, figsize=(18, 7))
    axes[0, 0].imshow(rgb)
    axes[0, 0].set_title("Original RGB · display stretch only")
    colors = np.array([[100, 91, 80], [60, 175, 70], [225, 50, 180], [130, 130, 130]], np.uint8)
    semantic = np.where(valid, truth, 3)
    axes[0, 1].imshow(colors[semantic])
    axes[0, 1].set_title("Expert weed/nonweed truth" if binary else "Expert soil/crop/weed truth")
    weed_truth = truth == 2
    for index, role in enumerate(ROLES):
        prediction = probabilities[role] >= 0.5
        axes[0, index + 2].imshow(np.where(valid, prediction, 0), vmin=0, vmax=1, cmap="gray")
        axes[0, index + 2].set_title(f"{role} · weed mask at 0.5")
        errors = np.zeros((*truth.shape, 3), np.uint8)
        errors[valid & prediction & ~weed_truth] = [230, 50, 50]
        errors[valid & ~prediction & weed_truth] = [40, 130, 255]
        errors[valid & prediction & weed_truth] = [30, 150, 65]
        errors[~valid] = 100
        axes[1, index].imshow(errors)
        axes[1, index].set_title(f"{role} · red FP / blue FN / green TP")
    axes[1, 4].imshow(probabilities["C2"], vmin=0, vmax=1, cmap="viridis")
    axes[1, 4].set_title("C2 · weed softmax (uncalibrated)")
    axes[1, 5].text(
        0,
        0.95,
        "A: original\nB: new recipe, maize only\nC: mixed data, from scratch\n"
        "C2: mixed-data replay from B\n\nFixed threshold 0.5\n"
        "Selected by filename order,\nnot prediction quality.\n\n"
        + (
            "Nonweed includes cotton/soil;\nno crop ground truth."
            if binary
            else "One German maize field;\nnot independent-field evidence."
        ),
        va="top",
    )
    for axis in axes.ravel():
        axis.axis("off")
    fig.suptitle(title)
    fig.tight_layout()
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destination, dpi=120)
    plt.close(fig)


def build(prepared, evaluation):
    prepared, evaluation = Path(prepared), Path(evaluation)
    manifest = json.loads((prepared / "manifest.json").read_text())
    rows = sorted([r for r in manifest["scenes"] if r["split"] == "test"], key=lambda r: r["id"])
    chosen = [rows[0], rows[len(rows) // 2], rows[-1]]
    output = evaluation / "comparisons"
    indexes = []
    for row in chosen:
        image, target = read_record(row, {"weedsgalore": "data/raw/weedsgalore-dataset"})
        p = {}
        for role in ROLES:
            with np.load(
                evaluation / role / "weedsgalore" / "predictions" / "weedsgalore" / f"{row['id']}.npz"
            ) as d:
                p[role] = d["probability"][2]
        dest = output / "weedsgalore" / f"{row['id']}.png"
        figure(
            display_rgb(image, target != 255),
            target,
            target != 255,
            p,
            dest,
            f"Held-out WeedsGalore {row['id']} · native-resolution predictions",
        )
        indexes.append(str(dest.relative_to(evaluation)))
    rows = json.loads((prepared / "cofly_holdout.local.json").read_text())
    for row in [rows[0], rows[len(rows) // 2], rows[-1]]:
        image, weeds = read_cofly_binary(row, "data/raw/cofly/CoFly-WeedDB")
        p = {}
        for role in ROLES:
            with np.load(evaluation / role / "cofly" / f"{row['id']}.npz") as d:
                p[role] = d["probability"]
        dest = output / "cofly" / f"{row['id']}.png"
        figure(
            display_rgb(image),
            np.where(weeds, 2, 0),
            np.ones(weeds.shape, bool),
            p,
            dest,
            f"Independent CoFly {row['id']} · binary weed task only",
            binary=True,
        )
        indexes.append(str(dest.relative_to(evaluation)))
    (output / "index.json").write_text(
        json.dumps(
            {
                "selection": "First, middle, last sorted source ID; independent of predictions",
                "images": indexes,
            },
            indent=2,
        )
    )
    print(json.dumps(indexes, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", default="data/processed/multidata-v4")
    parser.add_argument("--evaluation", default="results/multidata_evaluation")
    args = parser.parse_args()
    build(args.prepared, args.evaluation)
