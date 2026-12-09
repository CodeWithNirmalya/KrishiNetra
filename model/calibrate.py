"""Temperature scaling and a retake threshold for the shipped model.

  python calibrate.py --onnx krishinetra.onnx
Both are fitted on dev_plantdoc (farm photos from outside the main training sources), with
the crop known, as the API uses the model. Test splits only report the effect.
Writes calibration.json.
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch

from common import MODEL_DIR, load_classes
from evaluate import logits_for

TARGET_PRECISION = 0.85  # 0.90 would send about 7 farm photos in 10 back for a retake
MIN_ACCEPTED = 0.20  # a threshold that rejects almost everything is useless


def mask_by_crop(logits, truth, classes):
    """Keep only the logits of the requested crop (here, the crop of the true class)."""
    crops = np.array([c.split("_")[0] for c in classes])
    return np.where(crops[None, :] == crops[truth][:, None], logits, -1e4).astype(np.float32)


def softmax(logits, temperature):
    z = logits / temperature
    z -= z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


def ece(probs, truth, bins=15):
    confidence, correct = probs.max(1), probs.argmax(1) == truth
    edges = np.linspace(0, 1, bins + 1)
    total = 0.0
    for low, high in zip(edges[:-1], edges[1:]):
        m = (confidence > low) & (confidence <= high)
        if m.any():
            total += m.mean() * abs(correct[m].mean() - confidence[m].mean())
    return float(total)


def fit_temperature(logits, truth):
    log_t = torch.zeros(1, requires_grad=True)
    optimiser = torch.optim.LBFGS([log_t], lr=0.1, max_iter=200)
    x, y = torch.from_numpy(logits), torch.from_numpy(truth)

    def closure():
        optimiser.zero_grad()
        loss = torch.nn.functional.cross_entropy(x / log_t.exp(), y)
        loss.backward()
        return loss

    optimiser.step(closure)
    return float(log_t.exp().detach())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--onnx", required=True)
    parser.add_argument("--data", default=str(MODEL_DIR / "data" / "processed"))
    parser.add_argument("--out", default=str(MODEL_DIR / "calibration.json"))
    args = parser.parse_args()

    classes = load_classes()
    data = Path(args.data)
    with open(data / "splits.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    session = ort.InferenceSession(args.onnx, providers=["CPUExecutionProvider"])

    def load(split, domain=None):
        part = [r for r in rows if r["split"] == split and domain in (None, r["domain"])]
        truth = np.array([classes.index(r["label"]) for r in part], dtype=np.int64)
        if not part:
            return np.empty((0, len(classes)), np.float32), truth
        logits = logits_for(session, [data / r["path"] for r in part])
        return mask_by_crop(logits, truth, classes), truth

    dev_logits, dev_truth = load("dev_plantdoc")
    temperature = fit_temperature(dev_logits, dev_truth)

    probs = softmax(dev_logits, temperature)
    confidence, correct = probs.max(1), probs.argmax(1) == dev_truth
    curve = []
    for candidate in np.arange(0.50, 0.96, 0.05):
        accepted = confidence >= candidate
        if accepted.any():
            curve.append(
                {
                    "threshold": round(float(candidate), 2),
                    "accepted": round(float(accepted.mean()), 3),
                    "precision": round(float(correct[accepted].mean()), 3),
                }
            )
    usable = [c for c in curve if c["accepted"] >= MIN_ACCEPTED]
    good = [c for c in usable if c["precision"] >= TARGET_PRECISION]
    chosen = good[0] if good else max(usable, key=lambda c: c["precision"])
    threshold = chosen["threshold"]

    report = {}
    for split in ("dev_plantdoc", "test_plantdoc", "test_lab", "test_field_seen"):
        logits, truth = load(split)
        if not len(truth):
            continue
        before, after = softmax(logits, 1.0), softmax(logits, temperature)
        accepted = after.max(1) >= threshold
        correct = after.argmax(1) == truth
        report[split] = {
            "images": len(truth),
            "ece_before": round(ece(before, truth), 4),
            "ece_after": round(ece(after, truth), 4),
            "share_retake": round(float(1 - accepted.mean()), 4),
            "accuracy_accepted": round(float(correct[accepted].mean()), 4)
            if accepted.any()
            else None,
            "accuracy_rejected": round(float(correct[~accepted].mean()), 4)
            if (~accepted).any()
            else None,
        }
    result = {
        "temperature": round(temperature, 4),
        "confidence_threshold": threshold,
        "apply_crop_mask": True,
        "threshold_rule": f"lowest with precision >= {TARGET_PRECISION} on dev_plantdoc"
        + ("" if good else " (not reachable; best precision used)"),
        "dev_curve": curve,
        "report": report,
    }
    Path(args.out).write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
