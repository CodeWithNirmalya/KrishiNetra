"""Grad-CAM heat-map computed from the ONNX model alone (no PyTorch needed).

Grad-CAM weights each of the last 960 feature maps (7 x 7) by how much it raises the score of
the answered class, adds them up and keeps the positive part. In MobileNetV3 those maps go
straight into a global average pool and two linear layers, so the gradient has a closed form.
We read the two linear layers from the ONNX file and apply that form in numpy.
The result matches W1's PyTorch `explain.py` (checked on real photos, see the tests).
"""

import base64
import io

import numpy as np
import onnx
import onnxruntime as ort
from onnx import helper, numpy_helper, TensorProto
from PIL import Image

MAP_SIZE = 224


def _hardswish_slope(x):
    """Derivative of Hardswish: 0 below -3, 1 above 3, (2x + 3) / 6 in between."""
    return np.where(x <= -3, 0.0, np.where(x >= 3, 1.0, (2 * x + 3) / 6)).astype(np.float32)


class GradCam:
    def __init__(self, model_path):
        model = onnx.load(str(model_path))
        graph = model.graph
        produced = {out: node for node in graph.node for out in node.output}
        flatten = next(n for n in graph.node if n.op_type == "Flatten")
        pool = produced[flatten.input[0]]
        if pool.op_type != "GlobalAveragePool":
            raise ValueError("unexpected model layout: no global average pool before the classifier")
        self.features_name = pool.input[0]

        gemms = [n for n in graph.node if n.op_type == "Gemm"]
        if len(gemms) != 2:
            raise ValueError("unexpected model layout: expected two linear layers")
        weights = {i.name: numpy_helper.to_array(i) for i in graph.initializer}
        first, second = gemms
        self.w1, self.b1 = weights[first.input[1]], weights[first.input[2]]
        self.w2 = weights[second.input[1]]  # (classes, hidden); ONNX stores it transposed
        if self.w1.shape[1] != 960 or self.w2.shape[1] != self.w1.shape[0]:
            raise ValueError("unexpected model layout: layer sizes")

        graph.output.append(
            helper.make_tensor_value_info(self.features_name, TensorProto.FLOAT, None)
        )
        self.session = ort.InferenceSession(
            model.SerializeToString(), providers=["CPUExecutionProvider"]
        )

    def run(self, chw, class_index):
        """Return the 7 x 7 map in 0-1 for one prepared image (3 x 224 x 224) and class index."""
        features = self.session.run([self.features_name], {"input": chw[None]})[0][0]
        pooled = features.mean(axis=(1, 2))
        hidden = self.w1 @ pooled + self.b1
        # d(score of the class) / d(pooled), then spread equally over the 7 x 7 positions
        slope = self.w1.T @ (self.w2[class_index] * _hardswish_slope(hidden))
        cam = np.maximum(np.tensordot(slope, features, axes=(0, 0)), 0)
        peak = cam.max()
        return cam / peak if peak > 0 else cam

    def png_base64(self, chw, class_index):
        """Grey 224 x 224 PNG: 255 decided the answer, 0 had no effect. Stretch it over the photo."""
        cam = self.run(chw, class_index)
        grey = Image.fromarray((cam * 255).astype(np.uint8)).resize(
            (MAP_SIZE, MAP_SIZE), Image.BICUBIC
        )
        buffer = io.BytesIO()
        grey.save(buffer, "PNG")
        return base64.b64encode(buffer.getvalue()).decode("ascii")
