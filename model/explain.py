"""Grad-CAM heat-map and layer activations for one prepared image.

The ONNX file gives the answer; this runs the same weights in PyTorch to show which
areas pushed the model toward one class. Coarse (a 7x7 grid) and not a measure of
infected area.
"""

import threading

import numpy as np
import torch

from common import build_model, load_classes

EARLY_LAYER = 1  # 16 maps of 112x112: edges and colour
MIDDLE_LAYER = 6  # 40 maps of 28x28: spots and shapes
CAM_LAYER = -1  # last convolution block, 7x7


class Explainer:
    """Loads a train.py checkpoint and explains one image at a time."""

    def __init__(self, checkpoint_path):
        checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
        classes = load_classes()
        if checkpoint["classes"] != classes:
            raise ValueError("checkpoint classes differ from classes.json")
        self.model = build_model(len(classes), checkpoint["arch"])
        self.model.load_state_dict(checkpoint["model"])
        self.model.eval()
        self.lock = threading.Lock()
        self.seen = {}
        for name, index in (("early", EARLY_LAYER), ("middle", MIDDLE_LAYER), ("last", CAM_LAYER)):
            self.model.features[index].register_forward_hook(self._keep(name))

    def _keep(self, name):
        def hook(_module, _inputs, output):
            if name == "last":
                if output.requires_grad:
                    output.retain_grad()
                    self.seen[name] = output
            else:
                self.seen[name] = output.detach()[0].clone().numpy()

        return hook

    def logits(self, batch):
        """Plain forward pass, used to confirm these weights match the ONNX file."""
        with self.lock, torch.no_grad():
            return self.model(torch.from_numpy(batch)).numpy()

    def run(self, chw, class_index):
        """Return (cam, early, middle): cam is a 2-D array scaled to 0-1."""
        with self.lock, torch.enable_grad():
            self.seen.clear()
            x = torch.from_numpy(chw[None].copy()).requires_grad_(True)
            self.model.zero_grad(set_to_none=True)
            self.model(x)[0, class_index].backward()
            maps = self.seen["last"]
            weights = maps.grad.mean(dim=(2, 3), keepdim=True)
            cam = torch.relu((weights * maps).sum(dim=1))[0].detach().numpy()
            if cam.max() > 0:
                cam = cam / cam.max()
            return cam, self.seen["early"], self.seen["middle"]


def peak_box(cam, level=0.6):
    """Box (x0, y0, x1, y1 as fractions) around the hot region that holds the maximum."""
    if cam.max() <= 0:
        return None
    height, width = cam.shape
    start = tuple(int(i) for i in np.unravel_index(np.argmax(cam), cam.shape))
    region, todo = {start}, [start]
    while todo:
        r, c = todo.pop()
        for cell in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            inside = 0 <= cell[0] < height and 0 <= cell[1] < width
            if inside and cell not in region and cam[cell] >= level * cam.max():
                region.add(cell)
                todo.append(cell)
    rows = [r for r, _ in region]
    cols = [c for _, c in region]
    return [
        min(cols) / width,
        min(rows) / height,
        (max(cols) + 1) / width,
        (max(rows) + 1) / height,
    ]
