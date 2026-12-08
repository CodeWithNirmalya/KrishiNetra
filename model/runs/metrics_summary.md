# Evaluation of the exported ONNX model

## Lab photos (held-out PlantVillage)

1147 images, 7 of 11 classes present.

| Setting | Accuracy | Macro-F1 |
|---|---|---|
| All 11 classes | 0.989 | 0.990 |
| Crop known (only that crop's classes) | 0.991 | 0.992 |

| Class | Images | Precision (all 11) | Recall (all 11) | Recall (crop known) |
|---|---|---|---|---|
| tomato_early_blight | 150 | 0.980 | 0.967 | 0.967 |
| tomato_late_blight | 225 | 0.973 | 0.969 | 0.978 |
| tomato_leaf_curl_virus | 225 | 1.000 | 1.000 | 1.000 |
| tomato_healthy | 225 | 0.991 | 1.000 | 1.000 |
| potato_early_blight | 150 | 1.000 | 1.000 | 1.000 |
| potato_late_blight | 149 | 0.987 | 0.993 | 1.000 |
| potato_healthy | 23 | 1.000 | 1.000 | 1.000 |

Confusion matrix: `confusion_test_lab.png`

## Field photos from PlantDoc, held out (strictest test)

147 images, 6 of 11 classes present.

| Setting | Accuracy | Macro-F1 |
|---|---|---|
| All 11 classes | 0.673 | 0.689 |
| Crop known (only that crop's classes) | 0.796 | 0.808 |

| Class | Images | Precision (all 11) | Recall (all 11) | Recall (crop known) |
|---|---|---|---|---|
| tomato_early_blight | 23 | 0.708 | 0.739 | 0.913 |
| tomato_late_blight | 29 | 0.778 | 0.724 | 0.897 |
| tomato_leaf_curl_virus | 22 | 0.875 | 0.955 | 0.955 |
| tomato_healthy | 18 | 0.824 | 0.778 | 0.889 |
| potato_early_blight | 30 | 0.480 | 0.400 | 0.567 |
| potato_late_blight | 25 | 0.467 | 0.560 | 0.640 |

Confusion matrix: `confusion_test_plantdoc.png`

## Field photos, held out from sources used in training (optimistic)

477 images, 8 of 11 classes present.

| Setting | Accuracy | Macro-F1 |
|---|---|---|
| All 11 classes | 0.977 | 0.977 |
| Crop known (only that crop's classes) | 0.979 | 0.978 |

| Class | Images | Precision (all 11) | Recall (all 11) | Recall (crop known) |
|---|---|---|---|---|
| tomato_early_blight | 72 | 0.959 | 0.972 | 0.986 |
| tomato_late_blight | 59 | 1.000 | 0.949 | 0.949 |
| tomato_leaf_curl_virus | 84 | 0.988 | 0.988 | 0.988 |
| tomato_healthy | 69 | 0.986 | 1.000 | 1.000 |
| paddy_blast | 31 | 0.939 | 1.000 | 1.000 |
| paddy_brown_spot | 64 | 0.969 | 0.969 | 0.969 |
| paddy_bacterial_leaf_blight | 59 | 0.983 | 0.966 | 0.966 |
| paddy_healthy | 39 | 1.000 | 0.974 | 0.974 |

Confusion matrix: `confusion_test_field_seen.png`

## Potato field photos from a source never used in training (Indonesia)

505 images, 2 of 11 classes present.

| Setting | Accuracy | Macro-F1 |
|---|---|---|
| All 11 classes | 0.646 | 0.778 |
| Crop known (only that crop's classes) | 0.832 | 0.883 |

| Class | Images | Precision (all 11) | Recall (all 11) | Recall (crop known) |
|---|---|---|---|---|
| potato_late_blight | 305 | 0.950 | 0.620 | 0.816 |
| potato_healthy | 200 | 0.979 | 0.685 | 0.855 |

Confusion matrix: `confusion_test_new_field.png`

## Whole-plant paddy field photos (other half of this set trained on)

62 images, 2 of 11 classes present.

| Setting | Accuracy | Macro-F1 |
|---|---|---|
| All 11 classes | 0.806 | 0.809 |
| Crop known (only that crop's classes) | 0.806 | 0.809 |

| Class | Images | Precision (all 11) | Recall (all 11) | Recall (crop known) |
|---|---|---|---|---|
| paddy_blast | 37 | 0.805 | 0.892 | 0.892 |
| paddy_brown_spot | 25 | 0.895 | 0.680 | 0.680 |

Confusion matrix: `confusion_test_rice_field.png`
