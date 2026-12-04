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
4. If confidence is below `confidence_threshold` (0.75), ask for a retake.

A photo that is not a leaf of that crop can still get a confident answer. Nothing here detects "not a leaf".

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

Sources and licences: [`data/README.md`](data/README.md). Near-duplicates are removed before splitting. Several sources contain rotated or mirrored copies (one paddy set shrank from 4,624 files to about 255), and some copies with small rotations may remain.

## Releases

| Version | Date | Notes |
|---|---|---|
| v1 | 2026-12-04 | First real model: 11 classes, MobileNetV3-Large, temperature scaling and retake threshold |
| v2 | 2026-12-04 | Farm photos added; threshold now 0.75, temperature 1.30. Same classes and input |

To publish: on GitHub open **Releases > Draft a new release**, create tag `model-v2`, attach `krishinetra.onnx`, `calibration.json` and `classes.json`, and publish.

## Try it in the browser

Double-click `demo\run_demo.bat`, or run `.venv\Scripts\python demo\app.py` and open <http://127.0.0.1:8000>. It listens on this computer only.

The page shows the answer with a Grad-CAM heat-map ([`explain.py`](explain.py)) that can be compared with the photo by dragging, a "cover test" (hide a spot and ask again), layer pictures, and one-click sample photos from `demo_samples/` (make them with `data\make_samples.py`). The heat-map needs the PyTorch checkpoint the ONNX file was exported from, copied to `krishinetra.pt`; at start-up the app checks that both give the same logits. Grad-CAM is coarse (a 7x7 grid) and shows what pushed the answer, not how much leaf is infected.

## Charts and preprocessing pictures

`.venv\Scripts\python report.py` writes charts (00 to 07), preprocessing pictures (08 to 13), Grad-CAM examples (14) and one PDF of all of them to `runs/report/`. The demo page's **Charts** button shows charts 00 to 07 only.

## Not done yet

Severity estimate, the `explain()` function for the API (Grad-CAM so far runs only in the demo page; how the API should produce heat-maps is still to be decided), `MODEL_CARD.md` and demo-photo checks.
