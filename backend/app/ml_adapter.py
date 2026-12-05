"""Bridge to W1's model. Real ONNX if MODEL_PATH exists, else a labelled STUB so API/PWA work today.
W1 contract: input 1x3x224x224 float32 (ImageNet-normalised), output logits [1,N]; labels.json = list of N class names
like "Tomato___Late_blight". Optional: W1 may add `ml/explain.py` with heatmap(img, idx)->PNG bytes."""
import os, io, json, base64, hashlib
import numpy as np
from PIL import Image
_sess, _labels = None, None
MEAN, STD = np.array([.485, .456, .406], "f"), np.array([.229, .224, .225], "f")

def _load():
    global _sess, _labels
    if _labels is not None: return
    lp = os.getenv("LABELS_PATH", "models/labels.json")
    adv = os.path.join(os.path.dirname(__file__), "..", "data", "advice.json")
    _labels = json.load(open(lp)) if os.path.exists(lp) else [k for k in json.load(open(adv)) if k != "default"]
    mp = os.getenv("MODEL_PATH", "models/krishinetra.onnx")
    if os.path.exists(mp):
        import onnxruntime as ort
        _sess = ort.InferenceSession(mp, providers=["CPUExecutionProvider"])

def model_version() -> str:
    _load(); return "onnx" if _sess else "stub"

def severity(img: Image.Image) -> float:
    """Colour-threshold lesion share (% of leaf pixels). Placeholder for W1's segmentation."""
    hsv = np.array(img.resize((224, 224)).convert("HSV")).astype("f")
    h, s, v = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
    leaf = (s > .15) & (v > .1)
    lesion = leaf & (((h > 15) & (h < 70) & (s > .3) & (v < .75)) | (v < .25))
    return round(100 * float(lesion.sum()) / max(int(leaf.sum()), 1), 1)

def predict(raw: bytes, crop: str | None):
    _load()
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    idx = [i for i, l in enumerate(_labels) if not crop or l.lower().startswith(crop.lower() + "_")]
    if not idx: idx = list(range(len(_labels)))
    if _sess:
        x = ((np.array(img.resize((224, 224)), "f") / 255 - MEAN) / STD).transpose(2, 0, 1)[None]
        z = _sess.run(None, {_sess.get_inputs()[0].name: x})[0][0] / float(os.getenv("TEMPERATURE", "1"))
        z = z[idx]; p = np.exp(z - z.max()); p /= p.sum()
        k = int(p.argmax()); label, conf = _labels[idx[k]], float(p[k])
    else:  # deterministic stub from image hash
        h = int(hashlib.md5(raw).hexdigest(), 16)
        label, conf = _labels[idx[h % len(idx)]], .85
    heat = None
    try:
        from ml.explain import heatmap  # W1 optional
        heat = base64.b64encode(heatmap(img, _labels.index(label))).decode()
    except Exception: pass
    return label, round(conf, 4), severity(img), heat
