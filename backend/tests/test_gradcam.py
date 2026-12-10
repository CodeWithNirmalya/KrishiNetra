import base64
import io

import numpy as np
from PIL import Image

from app import ml_adapter


def set_threshold(monkeypatch, value):
    ml_adapter._load()
    monkeypatch.setitem(ml_adapter._calibration, "confidence_threshold", value)


def photo():
    rng = np.random.default_rng(1)
    pixels = rng.integers(0, 255, (160, 120, 3), dtype=np.uint8)
    buffer = io.BytesIO()
    Image.fromarray(pixels).save(buffer, "PNG")
    return buffer.getvalue()


def test_heatmap_is_a_grey_224_png_when_confident(monkeypatch):
    set_threshold(monkeypatch, 0.0)
    result = ml_adapter.predict(photo(), "tomato")
    heatmap = result[3]
    assert heatmap is not None
    grey = Image.open(io.BytesIO(base64.b64decode(heatmap)))
    assert grey.size == (224, 224) and grey.mode == "L"
    assert np.asarray(grey).max() > 0


def test_no_heatmap_for_a_retake(monkeypatch):
    set_threshold(monkeypatch, 1.1)
    assert ml_adapter.predict(photo(), "tomato")[3] is None


def test_heatmap_can_be_switched_off(monkeypatch):
    set_threshold(monkeypatch, 0.0)
    monkeypatch.setenv("HEATMAP", "0")
    assert ml_adapter.predict(photo(), "tomato")[3] is None
