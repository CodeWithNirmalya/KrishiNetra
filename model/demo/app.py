"""Small local web page to try the model on your own leaf photos.

  python demo/app.py                    # then open http://127.0.0.1:8000
  python demo/app.py --model runs/x.onnx --port 8001

The heat-map needs the checkpoint the ONNX file was exported from (--checkpoint,
default krishinetra.pt). Without it the page still gives answers.
Sample photos shown on the page come from --samples (see data/make_samples.py).
The Charts view shows the result charts in --charts (see report.py).

Only this computer can reach it unless you pass --host 0.0.0.0.
"""

import argparse
import base64
import io
import json
import re
import sys
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import IMAGE_SIZE, MEAN, MODEL_DIR, STD, load_classes, preprocess  # noqa: E402

MAX_BYTES = 15 * 1024 * 1024
# result charts only: the preprocessing pictures report.py also draws belong in the documents
CHARTS = {
    "00_before_after_farm_photos.png": "Before and after adding farm photos",
    "01_accuracy_by_test_set.png": "Accuracy on each test set",
    "02_per_disease_field.png": "Accuracy for each disease on field photos",
    "03_confusion_field.png": "Which diseases get confused with which",
    "04_retake_threshold.png": "Effect of the retake threshold",
    "05_model_comparison.png": "Comparison of the training runs",
    "06_training_curves.png": "Training loss and validation score by epoch",
    "07_training_photos_per_class.png": "Training photos for each class",
}

# Dark violet to orange to pale yellow: an examination lamp seen through an amber filter.
COLOURS = np.array(
    [[13, 8, 40], [62, 24, 112], [138, 40, 128], [214, 70, 82], [255, 138, 28], [255, 236, 150]],
    dtype=np.float32,
)


def colourise(values):
    """2-D array in 0-1 -> RGB uint8 using COLOURS."""
    position = np.clip(values, 0, 1) * (len(COLOURS) - 1)
    low = np.minimum(position.astype(int), len(COLOURS) - 2)
    mix = (position - low)[..., None]
    return (COLOURS[low] * (1 - mix) + COLOURS[low + 1] * mix).astype(np.uint8)


def data_url(image):
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def map_grid(maps, count=16, tile=96, gap=4):
    """The strongest `count` activation maps laid out as a square contact sheet."""
    strongest = np.argsort(-np.abs(maps).mean(axis=(1, 2)))[:count]
    side = int(count**0.5)
    sheet = Image.new("RGB", (side * tile + (side - 1) * gap,) * 2, (20, 16, 43))
    for slot, index in enumerate(strongest):
        channel = maps[index]
        channel = (channel - channel.min()) / (np.ptp(channel) or 1)
        picture = Image.fromarray(colourise(channel)).resize((tile, tile), Image.NEAREST)
        sheet.paste(picture, ((slot % side) * (tile + gap), (slot // side) * (tile + gap)))
    return data_url(sheet)


def heat_map(cam, size=224):
    """The Grad-CAM grid smoothed up to a grey image (0-255) and the position of its peak."""
    smooth = Image.fromarray((cam * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
    values = np.asarray(smooth)
    row, col = np.unravel_index(np.argmax(values), values.shape)
    return data_url(smooth), [(int(col) + 0.5) / size, (int(row) + 0.5) / size]


class Classifier:
    """The same steps the API should follow: crop mask, temperature, softmax, threshold."""

    def __init__(self, model_path, calibration_path, checkpoint_path=None):
        self.classes = load_classes()
        calibration = json.loads(Path(calibration_path).read_text(encoding="utf-8"))
        self.temperature = calibration["temperature"]
        self.threshold = calibration["confidence_threshold"]
        self.session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
        self.explainer = self._load_explainer(checkpoint_path)

    def _load_explainer(self, path):
        """Heat-map support, only if the checkpoint gives the same answers as the ONNX file."""
        if not path or not Path(path).is_file():
            print("No checkpoint found: heat-map is off.")
            return None
        from explain import Explainer

        explainer = Explainer(path)
        probe = np.random.default_rng(0).standard_normal((2, 3, IMAGE_SIZE, IMAGE_SIZE))
        probe = probe.astype(np.float32)
        gap = np.abs(explainer.logits(probe) - self.session.run(["logits"], {"input": probe})[0])
        if gap.max() > 1e-3:
            print("Checkpoint does not match the ONNX file: heat-map is off.")
            return None
        return explainer

    def predict(self, data, crop, explain=False):
        allowed = [i for i, name in enumerate(self.classes) if name.startswith(crop + "_")]
        if not allowed:
            raise ValueError("choose a crop: tomato, potato or paddy")
        try:
            batch = preprocess(Image.open(io.BytesIO(data)))[None]
        except Exception as exc:  # anything PIL cannot decode
            raise ValueError("that file is not a readable image") from exc
        start = time.perf_counter()
        logits = self.session.run(["logits"], {"input": batch})[0][0]
        model_ms = (time.perf_counter() - start) * 1000
        z = logits[allowed] / self.temperature
        probs = np.exp(z - z.max())
        probs /= probs.sum()
        ranked = sorted(zip(allowed, probs), key=lambda pair: -pair[1])
        results = [
            {"disease": self.classes[i][len(crop) + 1 :], "confidence": float(p)} for i, p in ranked
        ]
        answer = {
            "crop": crop,
            "retake": results[0]["confidence"] < self.threshold,
            "threshold": self.threshold,
            "results": results,
            "model_ms": model_ms,
        }
        if explain:
            answer["explain"] = self._explain(batch[0], int(ranked[0][0]))
        return answer

    def _explain(self, chw, class_index):
        """Pictures for the walkthrough: what the model saw, two layers, and the heat-map."""
        pixels = chw.transpose(1, 2, 0) * np.array(STD) + np.array(MEAN)
        seen = Image.fromarray((np.clip(pixels, 0, 1) * 255).round().astype(np.uint8))
        pictures = {"input": data_url(seen), "heat": None}
        if self.explainer:
            cam, early, middle = self.explainer.run(chw, class_index)
            heat, peak = heat_map(cam)
            pictures.update(early=map_grid(early), middle=map_grid(middle), heat=heat, peak=peak)
        return pictures


def list_samples(folder):
    """{"tomato/late_blight_1_plantdoc.jpg": (path, crop, disease)} for the sample photos."""
    found = {}
    for crop in ("tomato", "potato", "paddy"):
        for path in sorted(Path(folder, crop).glob("*.jpg")):
            disease = re.match(r"([a-z_]+?)_\d+_", path.name)
            if disease:
                found[f"{crop}/{path.name}"] = (path, crop, disease.group(1))
    return found


def thumbnail(path, size=220):
    image = ImageOps.fit(Image.open(path).convert("RGB"), (size, size))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=85)
    return buffer.getvalue()


def make_handler(classifier, samples, charts):
    page = (HERE / "index.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def send(self, status, body, content_type="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def fail(self, status, message):
            self.send(status, json.dumps({"error": message}).encode())

        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/":
                return self.send(HTTPStatus.OK, page, "text/html; charset=utf-8")
            if url.path == "/samples":
                listing = [{"id": k, "crop": c, "disease": d} for k, (_, c, d) in samples.items()]
                return self.send(HTTPStatus.OK, json.dumps(listing).encode())
            if url.path == "/charts":
                listing = [
                    {"name": name, "title": title}
                    for name, title in CHARTS.items()
                    if (charts / name).is_file()
                ]
                return self.send(HTTPStatus.OK, json.dumps(listing).encode())
            name = url.path.removeprefix("/chart/")
            if url.path.startswith("/chart/") and name in CHARTS and (charts / name).is_file():
                return self.send(HTTPStatus.OK, (charts / name).read_bytes(), "image/png")
            # only names from the listing are served, so no other file can be reached
            sample = samples.get(unquote(url.path.removeprefix("/sample/")))
            if url.path.startswith("/sample/") and sample:
                body = thumbnail(sample[0]) if url.query == "thumb" else sample[0].read_bytes()
                return self.send(HTTPStatus.OK, body, "image/jpeg")
            self.fail(HTTPStatus.NOT_FOUND, "not found")

        def do_POST(self):
            url = urlparse(self.path)
            if url.path != "/predict":
                return self.fail(HTTPStatus.NOT_FOUND, "not found")
            length = int(self.headers.get("Content-Length") or 0)
            if not 0 < length <= MAX_BYTES:
                return self.fail(HTTPStatus.BAD_REQUEST, "image must be under 15 MB")
            data = self.rfile.read(length)
            query = parse_qs(url.query)
            crop = query.get("crop", [""])[0]
            try:
                answer = classifier.predict(data, crop, explain=query.get("explain") == ["1"])
            except ValueError as exc:
                return self.fail(HTTPStatus.BAD_REQUEST, str(exc))
            self.send(HTTPStatus.OK, json.dumps(answer).encode())

    return Handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=str(MODEL_DIR / "krishinetra.onnx"))
    parser.add_argument("--calibration", default=str(MODEL_DIR / "calibration.json"))
    parser.add_argument("--checkpoint", default=str(MODEL_DIR / "krishinetra.pt"))
    parser.add_argument("--samples", default=str(MODEL_DIR / "demo_samples"))
    parser.add_argument("--charts", default=str(MODEL_DIR / "runs" / "report"))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    classifier = Classifier(args.model, args.calibration, args.checkpoint)
    handler = make_handler(classifier, list_samples(args.samples), Path(args.charts))
    server = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"Open http://127.0.0.1:{args.port}  (Ctrl+C to stop)", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
