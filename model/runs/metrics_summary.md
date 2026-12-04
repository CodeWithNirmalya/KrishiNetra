# Evaluation of the exported ONNX model

## Lab photos (held-out PlantVillage)

1147 images, 7 of 11 classes present.

| Setting | Accuracy | Macro-F1 |
|---|---|---|
| All 11 classes | 0.990 | 0.991 |
| Crop known (only that crop's classes) | 0.991 | 0.993 |

| Class | Images | Precision (all 11) | Recall (all 11) | Recall (crop known) |
|---|---|---|---|---|
| tomato_early_blight | 150 | 0.993 | 0.973 | 0.973 |
| tomato_late_blight | 225 | 0.973 | 0.978 | 0.982 |
| tomato_leaf_curl_virus | 225 | 1.000 | 0.991 | 0.991 |
| tomato_healthy | 225 | 0.983 | 1.000 | 1.000 |
| potato_early_blight | 150 | 1.000 | 1.000 | 1.000 |
| potato_late_blight | 149 | 0.993 | 0.993 | 1.000 |
| potato_healthy | 23 | 1.000 | 1.000 | 1.000 |

Confusion matrix: `confusion_test_lab.png`

## Field photos from PlantDoc, held out (strictest test)

147 images, 6 of 11 classes present.

| Setting | Accuracy | Macro-F1 |
|---|---|---|
| All 11 classes | 0.694 | 0.705 |
| Crop known (only that crop's classes) | 0.796 | 0.811 |

| Class | Images | Precision (all 11) | Recall (all 11) | Recall (crop known) |
|---|---|---|---|---|
| tomato_early_blight | 23 | 0.680 | 0.739 | 0.913 |
| tomato_late_blight | 29 | 0.909 | 0.690 | 0.828 |
| tomato_leaf_curl_virus | 22 | 0.808 | 0.955 | 0.955 |
| tomato_healthy | 18 | 0.789 | 0.833 | 0.889 |
| potato_early_blight | 30 | 0.500 | 0.400 | 0.600 |
| potato_late_blight | 25 | 0.548 | 0.680 | 0.680 |

Confusion matrix: `confusion_test_plantdoc.png`

## Field photos, held out from sources used in training (optimistic)

477 images, 8 of 11 classes present.

| Setting | Accuracy | Macro-F1 |
|---|---|---|
| All 11 classes | 0.979 | 0.979 |
| Crop known (only that crop's classes) | 0.979 | 0.979 |

| Class | Images | Precision (all 11) | Recall (all 11) | Recall (crop known) |
|---|---|---|---|---|
| tomato_early_blight | 72 | 0.972 | 0.958 | 0.958 |
| tomato_late_blight | 59 | 0.983 | 0.966 | 0.966 |
| tomato_leaf_curl_virus | 84 | 0.976 | 0.988 | 0.988 |
| tomato_healthy | 69 | 0.986 | 1.000 | 1.000 |
| paddy_blast | 31 | 0.969 | 1.000 | 1.000 |
| paddy_brown_spot | 64 | 0.984 | 0.984 | 0.984 |
| paddy_bacterial_leaf_blight | 59 | 0.983 | 0.966 | 0.966 |
| paddy_healthy | 39 | 0.974 | 0.974 | 0.974 |

Confusion matrix: `confusion_test_field_seen.png`
