"""Score the exported ONNX model on each test split, kept separate, as a markdown report.

python evaluate.py --onnx krishinetra.onnx --out runs/metrics_summary.md
"""

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import onnxruntime as ort  # noqa: E402
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support  # noqa: E402

from common import MODEL_DIR, load_classes, preprocess  # noqa: E402

TITLES = {
    "test_lab": "Lab photos (held-out PlantVillage)",
    "test_plantdoc": "Field photos from PlantDoc, held out (strictest test)",
    "test_field_seen": "Field photos, held out from sources used in training (optimistic)",
    "test_new_field": "Potato field photos from a source never used in training (Indonesia)",
    "test_rice_field": "Whole-plant paddy field photos (other half of this set trained on)",
}


def logits_for(session, paths, batch=64):
    out = []
    for i in range(0, len(paths), batch):
        images = np.stack([preprocess(p) for p in paths[i : i + batch]])
        out.append(session.run(["logits"], {"input": images})[0])
    return np.concatenate(out)


def crop_filtered(logits, truth, classes):
    """Predictions when only the true crop's classes are allowed (the API knows the crop)."""
    crops = np.array([c.split("_")[0] for c in classes])
    masked = np.where(crops[None, :] == crops[truth][:, None], logits, -np.inf)
    return masked.argmax(1)


def save_matrix(truth, preds, classes, path, title):
    matrix = confusion_matrix(truth, preds, labels=range(len(classes)))
    share = matrix / np.maximum(matrix.sum(1, keepdims=True), 1)
    fig, ax = plt.subplots(figsize=(9, 8))
    ax.imshow(share, cmap="Greens", vmin=0, vmax=1)
    ax.set_xticks(range(len(classes)), classes, rotation=60, ha="right", fontsize=8)
    ax.set_yticks(range(len(classes)), classes, fontsize=8)
    for (r, c), n in np.ndenumerate(matrix):
        if n:
            ax.text(
                c,
                r,
                n,
                ha="center",
                va="center",
                fontsize=7,
                color="white" if share[r, c] > 0.5 else "black",
            )
    ax.set_xlabel("predicted")
    ax.set_ylabel("true")
    ax.set_title(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--onnx", required=True)
    parser.add_argument("--data", default=str(MODEL_DIR / "data" / "processed"))
    parser.add_argument("--out", default=str(MODEL_DIR / "runs" / "metrics_summary.md"))
    args = parser.parse_args()

    classes = load_classes()
    data = Path(args.data)
    with open(data / "splits.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    session = ort.InferenceSession(args.onnx, providers=["CPUExecutionProvider"])
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    lines, numbers = ["# Evaluation of the exported ONNX model", ""], {}

    for split, title in TITLES.items():
        part = [r for r in rows if r["split"] == split]
        if not part:
            continue
        truth = np.array([classes.index(r["label"]) for r in part])
        logits = logits_for(session, [data / r["path"] for r in part])
        preds = logits.argmax(1)
        present = np.unique(truth)
        p, r, f, n = precision_recall_fscore_support(truth, preds, labels=present, zero_division=0)
        filtered = crop_filtered(logits, truth, classes)
        f_filtered = precision_recall_fscore_support(
            truth, filtered, labels=present, average="macro", zero_division=0
        )[2]
        numbers[split] = {
            "images": len(part),
            "accuracy": float(accuracy_score(truth, preds)),
            "macro_f1": float(f.mean()),
            "accuracy_crop_known": float(accuracy_score(truth, filtered)),
            "macro_f1_crop_known": float(f_filtered),
        }
        m = numbers[split]
        lines += [
            f"## {title}",
            "",
            f"{m['images']} images, {len(present)} of {len(classes)} classes present.",
            "",
            "| Setting | Accuracy | Macro-F1 |",
            "|---|---|---|",
            f"| All {len(classes)} classes | {m['accuracy']:.3f} | {m['macro_f1']:.3f} |",
            f"| Crop known (only that crop's classes) | {m['accuracy_crop_known']:.3f} "
            f"| {m['macro_f1_crop_known']:.3f} |",
            "",
            f"| Class | Images | Precision (all {len(classes)}) | Recall (all {len(classes)}) "
            "| Recall (crop known) |",
            "|---|---|---|---|---|",
        ]
        lines += [
            f"| {classes[c]} | {n[i]} | {p[i]:.3f} | {r[i]:.3f} "
            f"| {(filtered[truth == c] == c).mean():.3f} |"
            for i, c in enumerate(present)
        ]
        image = out.parent / f"confusion_{split}.png"
        save_matrix(truth, preds, classes, image, title)
        lines += ["", f"Confusion matrix: `{image.name}`", ""]

    out.write_text("\n".join(lines), encoding="utf-8")
    out.with_suffix(".json").write_text(json.dumps(numbers, indent=2))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
