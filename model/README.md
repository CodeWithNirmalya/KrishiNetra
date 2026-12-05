# W1: leaf-disease model

MobileNetV3 classifier for tomato, potato and paddy leaf diseases, exported to ONNX. Demo-grade. **Not for real agronomic decisions without expert verification.**

## For the team: start here

This is the `w1/model` branch. It carries the model files so you can use them straight after cloning:

```
git clone -b w1/model https://github.com/CodeWithNirmalya/KrishiNetra.git
cd KrishiNetra/model
```

| File | What it is |
|---|---|
| `krishinetra.onnx` | The model (v2, 16.9 MB). Use this for answers |
| `krishinetra.pt` | The same weights for PyTorch (17 MB). Needed only for the heat-map |
| [`classes.json`](classes.json) | The 11 class ids, in output order |
| [`calibration.json`](calibration.json) | `temperature` 1.2987 and `confidence_threshold` 0.75 |
| [`common.py`](common.py) | `preprocess()` and `load_classes()` |
| [`explain.py`](explain.py) | Grad-CAM heat-map |
| `demo_samples/<crop>/` | 44 test photos, named `<disease>_<number>_<source>.jpg` |
| `runs/report/` | Result charts, preprocessing pictures and one PDF of both |

The model files and photos are normally kept out of git. They are on this branch so the team can build now. **Decide together before merging them into `main`:** files stay in git history even if deleted later.

### What the model can and cannot do

- 8 diseases and 3 healthy classes across tomato, potato and paddy. See [Classes](#classes).
- The farmer must choose the crop. The model does not guess it for you.
- It cannot tell that a photo is not a leaf of that crop. It may still answer confidently.
- Potato is the weakest crop on web photos. Quote the figures in [Results](#results), not higher ones.
- **No severity estimate yet.**
- Demo-grade. Advice shown to farmers should say to confirm serious cases with a local officer.

### W2: API

| Item | Value |
|---|---|
| Input | name `input`, float32, NCHW, `N x 3 x 224 x 224` |
| Output | name `logits`, float32, `N x 11`, in `classes.json` order |
| Speed | about 2 to 3 ms per image on a laptop CPU or better |
| Packages for answers | `onnxruntime`, `numpy`, `pillow` |
| Extra packages for the heat-map | `torch`, `torchvision` |

**Preprocessing:** use `preprocess()` from `common.py`. It applies EXIF orientation, converts to RGB, resizes straight to 224x224 (bilinear, no crop), scales to 0-1 and normalises with mean `(0.485, 0.456, 0.406)` and std `(0.229, 0.224, 0.225)`.

**Answer:** keep only the requested crop's logits, divide by `temperature`, softmax, and ask for a retake below `confidence_threshold`. The accuracy figures with "crop known" depend on exactly these steps.

This runs as written from `model/` (from `api/`, add `model/` to `sys.path` and build the paths from it):

<!-- example: diagnose -->
```python
import json

import numpy as np
import onnxruntime as ort

from common import load_classes, preprocess

classes = load_classes()
with open("calibration.json", encoding="utf-8") as handle:
    calibration = json.load(handle)
session = ort.InferenceSession("krishinetra.onnx", providers=["CPUExecutionProvider"])


def diagnose(image, crop):
    """image: file path or PIL image. crop: "tomato", "potato" or "paddy"."""
    allowed = [i for i, name in enumerate(classes) if name.startswith(crop + "_")]
    if not allowed:
        raise ValueError("unknown crop")
    logits = session.run(["logits"], {"input": preprocess(image)[None]})[0][0]
    z = logits[allowed] / calibration["temperature"]
    probs = np.exp(z - z.max())
    probs /= probs.sum()
    best = int(probs.argmax())
    class_id = classes[allowed[best]]
    return {
        "class_id": class_id,
        "disease": class_id[len(crop) + 1 :],
        "confidence": float(probs[best]),
        "retake": bool(probs[best] < calibration["confidence_threshold"]),
    }
```

For uploaded bytes, pass `PIL.Image.open(io.BytesIO(data))`, and return an error if it cannot be opened.

When `retake` is true, do not show the disease as a diagnosis.

**Test the retake behaviour** with these two:

| Photo | Crop | Expected |
|---|---|---|
| `demo_samples/tomato/late_blight_1_tomato_netrokona.jpg` | tomato | `late_blight`, confidence about 0.87, no retake |
| `demo_samples/potato/late_blight_4_plantdoc.jpg` | potato | confidence about 0.55, retake |

**Heat-map** (optional field). It needs PyTorch and `krishinetra.pt`; the ONNX file alone cannot produce it. This returns the photo with the areas that drove the answer tinted orange:

<!-- example: heatmap -->
```python
import numpy as np
from PIL import Image, ImageOps

from common import load_classes, preprocess
from explain import Explainer

explainer = Explainer("krishinetra.pt")


def heat_map(image_path, class_id):
    cam, _, _ = explainer.run(preprocess(image_path), load_classes().index(class_id))
    photo = ImageOps.exif_transpose(Image.open(image_path)).convert("RGB")
    mask = Image.fromarray((cam * 255).astype(np.uint8)).resize(photo.size, Image.BICUBIC)
    tint = Image.new("RGB", photo.size, (255, 120, 0))
    return Image.composite(tint, photo, mask.point(lambda value: int(value * 0.6)))
```

If the hosting plan cannot fit PyTorch, return no heat-map for now and tell W1. Other ways of making it are not built.

**Open points between W1 and W2:** whether the API produces the heat-map this way; the severity field (empty until built); and `docs/openapi.yaml`, which is not on GitHub yet, so W1 has not checked the field names against it.

### W3: outbreak, risk and alerts

Suggestions, since these rules are W3's to decide:

- Use the class ids from `classes.json` for detections and simulated data.
- Diseases to cluster and to set risk rules for: `tomato_early_blight`, `tomato_late_blight`, `tomato_leaf_curl_virus`, `potato_early_blight`, `potato_late_blight`, `paddy_blast`, `paddy_brown_spot`, `paddy_bacterial_leaf_blight`.
- `*_healthy` results should not form clusters.
- Do not count retake results as detections.
- There is no severity value to weight by yet.

### W4: farmer app

- Make the farmer choose the crop before sending the photo.
- Ask for one leaf, filling most of the frame, in good light. Whole-plant and cluttered photos are harder.
- If you shrink the photo on the phone, keep its rotation correct.
- On a retake result, show "Please take another photo", not a disease. Expect this often: 35% of the PlantDoc field test.
- Handle a missing heat-map and a missing severity.
- Label the heat-map "areas that influenced the answer". It is coarse and is **not** the infected area.
- `retake: false` is not certainty: accepted PlantDoc photos were 89% correct.

### W5: map, alerts and officer dashboard

- The class ids and the healthy and retake notes above apply to the mock API too.
- For officers, show the photo beside the disease and confidence, so the officer can judge it. A heat-map, if sent, is a hint and not proof.

### Try it on your own laptop

Windows, Python 3.12, no GPU needed:

```
python -m venv .venv
.venv\Scripts\pip install torch torchvision onnxruntime numpy pillow
.venv\Scripts\python demo\app.py
```

Then open <http://127.0.0.1:8000>.

## Classes

Tomato: early blight, late blight, leaf curl virus, healthy. Potato: early blight, late blight, healthy. Paddy: blast, brown spot, bacterial leaf blight, healthy.

## Results

Model v2: MobileNetV3-Large (run `G_farm_warm`: v1 trained further with new farm photos). Full per-class tables: [`runs/metrics_summary.md`](runs/metrics_summary.md).

| Test set | Images | v1, crop known | **v2, crop known** | v2, all 11 classes |
|---|---|---|---|---|
| Field photos from PlantDoc | 147 | 0.80 | **0.80** | 0.67 |
| Potato farm never trained on (Indonesia) | 505 | 0.68 | **0.83** | 0.65 |
| Whole-plant paddy (v2 trained on the other half of this set) | 62 | 0.03 | **0.81** | 0.81 |
| Field photos from training sources (optimistic) | 477 | 0.98 | **0.98** | 0.98 |
| Lab photos (PlantVillage) | 1147 | 0.99 | **0.99** | 0.99 |

With the 0.75 threshold and crop known, on the PlantDoc test: 35% of photos are sent back for a retake; the accepted ones are 89% correct, the rejected ones would have been 62% correct.

Read these with care:

- **Quote the PlantDoc and Indonesia rows.** The Indonesia set has only two potato classes (late blight, healthy).
- **The paddy gain is not proof for new farms:** half of that set was trained on. No paddy test comes from a collection the model never saw, and no paddy photo comes from Tamil Nadu.
- **Potato is still weak on PlantDoc:** with the crop known, early blight recall is 0.57 and late blight 0.64, each one photo lower than v1.
- With all 11 classes open, PlantDoc accuracy fell from 0.69 to 0.67.
- Half of PlantDoc was used in training, so it is not a never-seen source.
- 147 images is a small test: expect several points of uncertainty.
- Calibration is fitted for farm photos, so confidence on clean lab photos is lower than their real accuracy.

## How it was chosen

Runs were compared on tuning photos (`dev_plantdoc`, 101 images, and `val`).

| Run | Setup | PlantDoc tuning, all classes | PlantDoc tuning, crop known |
|---|---|---|---|
| small_v2 | Small, basic augmentation | 0.45 | 0.61 |
| B_strong | Small, strong augmentation, no PlantDoc | 0.47 | 0.59 |
| C_strong_pd | Small, strong augmentation, PlantDoc 50% | 0.60 | 0.76 |
| D_large_pd | Large, strong augmentation, PlantDoc 50% | 0.68 | 0.75 |
| F_finetune (v1) | D, then 12 more epochs at a low rate | 0.73 | 0.77 |
| **G_farm_warm (v2)** | F, then 15 epochs with the farm photos added | **0.70** | **0.76** |
| H_farm_full | From ImageNet on all photos, 25 epochs | 0.66 | 0.69 |
| I_farm_finetune | H, then 12 more epochs | 0.71 | 0.73 |

G was the best new run on `val` (0.975 against 0.941 for v1 on the same photos, which include sources v1 never saw). On PlantDoc tuning it is 3 photos behind v1. The decision to replace v1 also took the test results above into account, so those are slightly less independent than a test nobody looked at before choosing.

## Reproduce

Run from `model/`, with Python 3.12 and an NVIDIA GPU. The order matters: v1 was trained before the farm photos were added.

```
python -m venv .venv
.venv\Scripts\pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python data\download.py
.venv\Scripts\python data\prepare.py
.venv\Scripts\python train.py --strong --arch large --batch 64 --lr 4e-4 --epochs 25 --patience 25 --name D_large_pd
.venv\Scripts\python train.py --init runs\D_large_pd\best.pt --strong --arch large --batch 64 --lr 6e-5 --epochs 12 --patience 12 --boost-source plantdoc=4 --save-last --name F_finetune
.venv\Scripts\python data\download_farm.py
.venv\Scripts\python data\prepare_extra.py
.venv\Scripts\python train.py --init runs\F_finetune\best.pt --strong --arch large --batch 64 --lr 1.5e-4 --epochs 15 --patience 15 --boost-source plantdoc=3 --boost-source rice_dhan=3 --save-last --name G_farm_warm
.venv\Scripts\python export_onnx.py --weights runs\G_farm_warm\best.pt --arch large --out krishinetra.onnx --split-csv data\processed\splits.csv
.venv\Scripts\python evaluate.py --onnx krishinetra.onnx
.venv\Scripts\python calibrate.py --onnx krishinetra.onnx
```

Parity check of v2 on 50 real test images: max absolute logit difference 5.6e-06 (limit 1e-3).

## Data

Sources and licences: [`data/README.md`](data/README.md). The photos in `demo_samples/` and inside the report pictures come from those datasets (CC0 or CC BY 4.0); keep that credit list with them. Near-duplicates are removed before splitting. Several sources contain rotated or mirrored copies (one paddy set shrank from 4,624 files to about 255), and some copies with small rotations may remain.

## Releases

| Version | Date | Notes |
|---|---|---|
| v1 | 2026-12-04 | First real model: 11 classes, MobileNetV3-Large, temperature scaling and retake threshold |
| v2 | 2026-12-04 | Farm photos added; threshold now 0.75, temperature 1.30. Same classes and input |

The model files are on the `w1/model` branch. No GitHub release has been published.

## Try it in the browser

Double-click `demo\run_demo.bat`, or run `.venv\Scripts\python demo\app.py` and open <http://127.0.0.1:8000>. It listens on this computer only.

The page shows the answer with a Grad-CAM heat-map ([`explain.py`](explain.py)) that can be compared with the photo by dragging, a "cover test" (hide a spot and ask again), layer pictures, and one-click sample photos from `demo_samples/` (make them with `data\make_samples.py`). The heat-map needs the PyTorch checkpoint the ONNX file was exported from (`krishinetra.pt`); at start-up the app checks that both give the same logits. Grad-CAM is coarse (a 7x7 grid) and shows what pushed the answer, not how much leaf is infected.

## Charts and preprocessing pictures

`.venv\Scripts\python report.py` writes charts (00 to 07), preprocessing pictures (08 to 13), Grad-CAM examples (14) and one PDF of all of them to `runs/report/`. The demo page's **Charts** button shows charts 00 to 07 only.

## Not done yet

Severity estimate, the single `explain()` function for the API (heat-map and severity together), `MODEL_CARD.md` and demo-photo checks.
