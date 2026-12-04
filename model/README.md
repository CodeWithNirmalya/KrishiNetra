# W1: leaf-disease model

MobileNetV3 classifier for tomato, potato and paddy leaf diseases, exported to ONNX. Demo-grade. **Not for real agronomic decisions without expert verification.**

## For W2 (API)

| Item | Value |
|---|---|
| File | `krishinetra.onnx` (16.9 MB, release asset, not in git) |
| Placeholder | `placeholder/krishinetra_placeholder.onnx`: random weights, correct shapes, returns the same output for any image |
| Input | name `input`, float32, NCHW, `N x 3 x 224 x 224` |
| Output | name `logits`, float32, `N x 11`, in [`classes.json`](classes.json) order |
| CPU speed | about 2.5 ms per image on an i5-13450HX |

**Preprocessing** (copy `preprocess()` in [`common.py`](common.py)): apply EXIF orientation, convert to RGB, resize straight to 224x224 (bilinear, no crop), scale to 0-1, normalise with mean `(0.485, 0.456, 0.406)` and std `(0.229, 0.224, 0.225)`.

**Turning logits into an answer.** The accuracy figures below with "crop known", and the threshold, depend on steps 1 to 4:

1. Keep only the logits of the requested crop (class ids start with `tomato_`, `potato_` or `paddy_`).
2. Divide them by `temperature` from [`calibration.json`](calibration.json).
3. Softmax. The largest value is the confidence.
4. If confidence is below `confidence_threshold` (0.70), ask for a retake.

A photo that is not a leaf of that crop can still get a confident answer. Nothing here detects "not a leaf".

## Classes

Tomato: early blight, late blight, leaf curl virus, healthy. Potato: early blight, late blight, healthy. Paddy: blast, brown spot, bacterial leaf blight, healthy.

## Results

Model v1: MobileNetV3-Large, with a final fine-tuning pass (run `F_finetune`). Full per-class tables: [`runs/metrics_summary.md`](runs/metrics_summary.md).

| Test set | Images | Accuracy, all 11 classes | Accuracy, crop known |
|---|---|---|---|
| **Field photos from PlantDoc (strictest)** | 147 | **0.69** | **0.80** |
| Lab photos (PlantVillage) | 1147 | 0.99 | 0.99 |
| Field photos from training sources (optimistic) | 477 | 0.98 | 0.98 |

With the 0.70 threshold and crop known, on the PlantDoc test: 29% of photos are sent back for a retake; the accepted ones are 89% correct, the rejected ones would have been 57% correct.

Read these with care:

- **Quote the PlantDoc row.** The other two share cameras and backgrounds with training data.
- **Potato is weak on field photos:** with the crop known, early blight recall is 0.60 and late blight 0.68.
- **Healthy potato** has 114 lab training photos and no field test.
- **Paddy has no independent field test.** Its numbers are optimistic. No paddy photo comes from Tamil Nadu.
- PlantDoc photos were also used in training (a different 50%), so this is not a never-seen source. Without them, accuracy on PlantDoc was about 0.46 on the tuning split.
- 147 images is a small test: expect several points of uncertainty.
- Calibration is fitted for farm photos, so confidence on clean lab photos is lower than their real accuracy.

## How it was chosen

Five models were compared on `dev_plantdoc` (101 images), never on the test photos.

| Run | Setup | All classes | Crop known |
|---|---|---|---|
| small_v2 | Small, basic augmentation | 0.45 | 0.61 |
| B_strong | Small, strong augmentation, no PlantDoc | 0.47 | 0.59 |
| C_strong_pd | Small, strong augmentation, PlantDoc 50% | 0.60 | 0.76 |
| D_large_pd | Large, strong augmentation, PlantDoc 50% | 0.68 | 0.75 |
| **F_finetune** | D, then 12 more epochs at a low rate, PlantDoc drawn 4x more often | **0.73** | **0.77** |

F's lead over D is a few photos out of 101, within noise; it was ahead on every tuning and validation measure.

The first model (small_v2) was also scored on all 498 PlantDoc photos before they were re-split: 0.45 on all classes, 0.62 with the crop known.

## Reproduce

Run from `model/`, with Python 3.12 and an NVIDIA GPU.

```
python -m venv .venv
.venv\Scripts\pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python data\download.py
.venv\Scripts\python data\prepare.py
.venv\Scripts\python train.py --strong --arch large --batch 64 --lr 4e-4 --epochs 25 --patience 25 --name D_large_pd
.venv\Scripts\python train.py --init runs\D_large_pd\best.pt --strong --arch large --batch 64 --lr 6e-5 --epochs 12 --patience 12 --boost-source plantdoc=4 --save-last --name F_finetune
.venv\Scripts\python export_onnx.py --weights runs\F_finetune\best.pt --out krishinetra.onnx --split-csv data\processed\splits.csv
.venv\Scripts\python evaluate.py --onnx krishinetra.onnx
.venv\Scripts\python calibrate.py --onnx krishinetra.onnx
```

Parity check of v1 on 50 real test images: max absolute logit difference 6.2e-06 (limit 1e-3).

## Data

Sources and licences: [`data/README.md`](data/README.md). Near-duplicates are removed before splitting. Several sources contain rotated or mirrored copies (one paddy set shrank from 4,624 files to about 255), and some copies with small rotations may remain.

## Releases

| Version | Date | Notes |
|---|---|---|
| v1 | 2026-12-04 | First real model: 11 classes, MobileNetV3-Large, temperature scaling and retake threshold |

To publish: on GitHub open **Releases > Draft a new release**, create tag `model-v1`, attach `krishinetra.onnx`, `calibration.json` and `classes.json`, and publish.

## Try it in the browser

Double-click `demo\run_demo.bat`, or run `.venv\Scripts\python demo\app.py` and open <http://127.0.0.1:8000>. It listens on this computer only.

The page shows the answer with a Grad-CAM heat-map ([`explain.py`](explain.py)) that can be compared with the photo by dragging, a "cover test" (hide a spot and ask again), layer pictures, and one-click sample photos from `demo_samples/` (make them with `data\make_samples.py`). The heat-map needs the PyTorch checkpoint the ONNX file was exported from, copied to `krishinetra.pt`; at start-up the app checks that both give the same logits. Grad-CAM is coarse (a 7x7 grid) and shows what pushed the answer, not how much leaf is infected.

## Charts and preprocessing pictures

`.venv\Scripts\python report.py --label "Model v1"` writes charts (01 to 07), preprocessing pictures (08 to 13), Grad-CAM examples (14) and one PDF of all of them to `runs/report/`. The demo page's **Charts** button shows charts 01 to 07 only.

## Not done yet

Severity estimate, the `explain()` function for the API (Grad-CAM so far runs only in the demo page; how the API should produce heat-maps is still to be decided), `MODEL_CARD.md` and demo-photo checks.
