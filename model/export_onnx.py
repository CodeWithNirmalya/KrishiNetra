"""Export MobileNetV3 to ONNX and check that ONNX Runtime matches PyTorch.

Placeholder (random weights):
  python export_onnx.py --out placeholder/krishinetra_placeholder.onnx
Trained model, parity on real images:
  python export_onnx.py --weights runs/<run>/best.pt --out krishinetra.onnx \
      --split-csv data/processed/splits.csv
"""

import argparse
import csv
import random
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch

from common import IMAGE_SIZE, build_model, load_classes, preprocess

TOLERANCE = 1e-3


def real_images(split_csv, count, seed=0):
    """A fixed random sample of test images listed by prepare.py."""
    with open(split_csv, newline="", encoding="utf-8") as fh:
        paths = [r["path"] for r in csv.DictReader(fh) if r["split"].startswith("test")]
    random.Random(seed).shuffle(paths)
    base = Path(split_csv).parent
    return np.stack([preprocess(base / p) for p in paths[:count]])


def parity(model, onnx_path, batch):
    """Return (max abs logit difference, median single-image CPU latency in ms)."""
    session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    with torch.no_grad():
        expected = model(torch.from_numpy(batch)).numpy()
    actual = session.run(["logits"], {"input": batch})[0]
    timings = []
    for sample in batch:
        start = time.perf_counter()
        session.run(["logits"], {"input": sample[None]})
        timings.append((time.perf_counter() - start) * 1000)
    return float(np.abs(expected - actual).max()), float(np.median(timings))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", help="checkpoint from train.py; omit for random weights")
    parser.add_argument("--out", required=True)
    parser.add_argument("--arch", default="small", choices=["small", "large"])
    parser.add_argument("--split-csv", help="use 50 real test images for the parity check")
    args = parser.parse_args()

    torch.manual_seed(0)
    classes = load_classes()
    arch, state = args.arch, None
    if args.weights:
        checkpoint = torch.load(args.weights, map_location="cpu", weights_only=True)
        if checkpoint["classes"] != classes:
            raise SystemExit("checkpoint classes differ from classes.json")
        arch, state = checkpoint["arch"], checkpoint["model"]
    model = build_model(len(classes), arch)
    if state:
        model.load_state_dict(state)
    model.eval()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    dummy = torch.randn(1, 3, IMAGE_SIZE, IMAGE_SIZE)
    torch.onnx.export(
        model,
        dummy,
        str(out),
        opset_version=17,
        input_names=["input"],
        output_names=["logits"],
        dynamic_axes={"input": {0: "batch"}, "logits": {0: "batch"}},
        dynamo=False,
    )

    if args.split_csv:
        batch, kind = real_images(args.split_csv, 50), "real test images"
    else:
        batch = np.random.default_rng(0).standard_normal((8, 3, IMAGE_SIZE, IMAGE_SIZE))
        batch, kind = batch.astype(np.float32), "random inputs"
    diff, latency = parity(model, out, batch)
    print(f"arch={arch} classes={len(classes)} file={out} ({out.stat().st_size / 1e6:.2f} MB)")
    print(f"parity on {len(batch)} {kind}: max abs diff = {diff:.2e} (limit {TOLERANCE})")
    print(f"ONNX Runtime CPU latency: {latency:.1f} ms per image (median)")
    if diff >= TOLERANCE:
        raise SystemExit("PARITY CHECK FAILED")
    print("PARITY CHECK PASSED")


if __name__ == "__main__":
    main()
