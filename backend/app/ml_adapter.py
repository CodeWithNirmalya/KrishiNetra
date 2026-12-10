
"""W1 ONNX model integration for the W2 FastAPI backend."""

import io
import json
import logging
import os
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps

# Resolve model paths from the project root, not the terminal directory.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = PROJECT_ROOT / "model"

MODEL_PATH = MODEL_DIR / "krishinetra.onnx"
CLASSES_PATH = MODEL_DIR / "classes.json"
CALIBRATION_PATH = MODEL_DIR / "calibration.json"

MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)

_session = None
_classes = None
_calibration = None


def _load():
    global _session, _classes, _calibration

    if _session is not None:
        return

    if not MODEL_PATH.exists():
        raise RuntimeError(f"ONNX model not found: {MODEL_PATH}")

    class_data = json.loads(CLASSES_PATH.read_text(encoding="utf-8"))
    _classes = [item["id"] for item in class_data["classes"]]

    _calibration = json.loads(
        CALIBRATION_PATH.read_text(encoding="utf-8")
    )

    _session = ort.InferenceSession(
        str(MODEL_PATH),
        providers=["CPUExecutionProvider"]
    )


def model_version() -> str:
    _load()
    return "w1-onnx"

def confidence_threshold() -> float:
    _load()
    return float(_calibration["confidence_threshold"])


_gradcam = None
_gradcam_failed = False


def _heatmap(chw, class_index):
    """Grey Grad-CAM PNG (base64), or None when it cannot be made."""
    global _gradcam, _gradcam_failed
    if _gradcam_failed or os.getenv("HEATMAP", "1") == "0":
        return None
    try:
        if _gradcam is None:
            from .gradcam import GradCam

            _gradcam = GradCam(MODEL_PATH)
        return _gradcam.png_base64(chw, class_index)
    except Exception:
        _gradcam_failed = True  # do not retry on every photo
        logging.getLogger(__name__).exception("Grad-CAM heat-map is off")
        return None


def predict(raw: bytes, crop: str | None):
    _load()

    # Validate selected crop.
    crop = (crop or "").strip().lower()

    if crop not in {"tomato", "potato", "paddy"}:
        raise ValueError("Unsupported crop")

    # Keep only classes belonging to the selected crop.
    indices = [
        i for i, class_id in enumerate(_classes)
        if class_id.startswith(crop + "_")
    ]

    if not indices:
        raise ValueError("No classes found for selected crop")

    # Match W1 preprocessing exactly.
    image = Image.open(io.BytesIO(raw))
    image = ImageOps.exif_transpose(image).convert("RGB")
    image = image.resize((224, 224), Image.BILINEAR)

    array = np.asarray(image, dtype=np.float32) / 255.0
    array = (array - MEAN) / STD
    tensor = array.transpose(2, 0, 1)[None]

    # ONNX inference.
    input_name = _session.get_inputs()[0].name
    logits = _session.run(
        ["logits"],
        {input_name: tensor}
    )[0][0]

    # Apply crop mask and W1 temperature calibration.
    temperature = float(_calibration["temperature"])
    threshold = float(_calibration["confidence_threshold"])

    selected_logits = logits[indices] / temperature

    # Stable softmax.
    exp_values = np.exp(selected_logits - np.max(selected_logits))
    probabilities = exp_values / exp_values.sum()

    best_index = int(np.argmax(probabilities))
    class_id = _classes[indices[best_index]]
    confidence = float(probabilities[best_index])

    # Convert W1 class ID to W2 advice key.
    parts = class_id.split("_", 1)
    disease = parts[1]

    advice_label = f"{crop.capitalize()}___{disease.capitalize()}"
    if disease == "healthy":
        advice_label = f"{crop.capitalize()}___healthy"

    # W1 gives no validated severity estimate yet, so it stays empty.
    severity = None
    # Grad-CAM heat-map: only for answers we would show (not retakes). Never blocks a diagnosis.
    heatmap = None
    if confidence >= threshold:
        heatmap = _heatmap(tensor[0], indices[best_index])

    # Keep the four-value return contract used by main.py.
    # main.py will apply the same W1 threshold before storing.
    return advice_label, round(confidence, 4), severity, heatmap
