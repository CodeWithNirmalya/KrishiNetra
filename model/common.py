"""Shared by every W1 script: class list, preprocessing (the I/O contract) and the network."""

import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

MODEL_DIR = Path(__file__).resolve().parent
IMAGE_SIZE = 224
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)


def load_classes():
    """Class ids in output order, from classes.json."""
    data = json.loads((MODEL_DIR / "classes.json").read_text(encoding="utf-8"))
    return [c["id"] for c in data["classes"]]


def preprocess(image):
    """PIL image (or path) -> float32 CHW array exactly as the model expects it."""
    if not isinstance(image, Image.Image):
        image = Image.open(image)
    image = ImageOps.exif_transpose(image).convert("RGB")
    image = image.resize((IMAGE_SIZE, IMAGE_SIZE), Image.BILINEAR)
    array = np.asarray(image, dtype=np.float32) / 255.0
    array = (array - np.array(MEAN, np.float32)) / np.array(STD, np.float32)
    return array.transpose(2, 0, 1)


def build_model(num_classes, arch="small", pretrained=False):
    """Torchvision MobileNetV3 with the last layer replaced."""
    import torch.nn as nn
    from torchvision import models

    if arch == "small":
        weights = models.MobileNet_V3_Small_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.mobilenet_v3_small(weights=weights)
    elif arch == "large":
        weights = models.MobileNet_V3_Large_Weights.IMAGENET1K_V2 if pretrained else None
        model = models.mobilenet_v3_large(weights=weights)
    else:
        raise ValueError(f"unknown arch: {arch}")
    model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, num_classes)
    return model


def git_commit():
    """Current commit hash, or 'unknown'."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=MODEL_DIR, capture_output=True, text=True, check=True
        )
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
