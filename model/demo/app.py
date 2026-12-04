"""Small local web page to try the model on your own leaf photos.

  python demo/app.py                    # then open http://127.0.0.1:8000
  python demo/app.py --model runs/x.onnx --port 8001

Only this computer can reach it unless you pass --host 0.0.0.0.
"""

import argparse
import io
import json
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np
import onnxruntime as ort
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import MODEL_DIR, load_classes, preprocess  # noqa: E402

MAX_BYTES = 15 * 1024 * 1024


class Classifier:
    """The same steps the API should follow: crop mask, temperature, softmax, threshold."""

    def __init__(self, model_path, calibration_path):
        self.classes = load_classes()
        calibration = json.loads(Path(calibration_path).read_text(encoding="utf-8"))
        self.temperature = calibration["temperature"]
        self.threshold = calibration["confidence_threshold"]
        self.session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])

    def predict(self, data, crop):
        allowed = [i for i, name in enumerate(self.classes) if name.startswith(crop + "_")]
        if not allowed:
            raise ValueError("choose a crop: tomato, potato or paddy")
        try:
            batch = preprocess(Image.open(io.BytesIO(data)))[None]
        except Exception as exc:  # anything PIL cannot decode
            raise ValueError("that file is not a readable image") from exc
        logits = self.session.run(["logits"], {"input": batch})[0][0]
        z = logits[allowed] / self.temperature
        probs = np.exp(z - z.max())
        probs /= probs.sum()
        ranked = sorted(zip(allowed, probs), key=lambda pair: -pair[1])
        results = [
            {"disease": self.classes[i][len(crop) + 1 :], "confidence": float(p)}
            for i, p in ranked
        ]
        return {
            "crop": crop,
            "retake": results[0]["confidence"] < self.threshold,
            "threshold": self.threshold,
            "results": results,
        }


def make_handler(classifier):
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
            if urlparse(self.path).path == "/":
                self.send(HTTPStatus.OK, page, "text/html; charset=utf-8")
            else:
                self.fail(HTTPStatus.NOT_FOUND, "not found")

        def do_POST(self):
            url = urlparse(self.path)
            if url.path != "/predict":
                return self.fail(HTTPStatus.NOT_FOUND, "not found")
            length = int(self.headers.get("Content-Length") or 0)
            if not 0 < length <= MAX_BYTES:
                return self.fail(HTTPStatus.BAD_REQUEST, "image must be under 15 MB")
            data = self.rfile.read(length)
            crop = parse_qs(url.query).get("crop", [""])[0]
            try:
                answer = classifier.predict(data, crop)
            except ValueError as exc:
                return self.fail(HTTPStatus.BAD_REQUEST, str(exc))
            self.send(HTTPStatus.OK, json.dumps(answer).encode())

    return Handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=str(MODEL_DIR / "krishinetra.onnx"))
    parser.add_argument("--calibration", default=str(MODEL_DIR / "calibration.json"))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    classifier = Classifier(args.model, args.calibration)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(classifier))
    print(f"Open http://127.0.0.1:{args.port}  (Ctrl+C to stop)", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
