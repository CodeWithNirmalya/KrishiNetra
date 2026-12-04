# Evaluation of the exported ONNX model

## Lab photos (held-out PlantVillage)

1147 images, 7 of 11 classes present.

| Setting | Accuracy | Macro-F1 |
|---|---|---|
| All 11 classes | 0.983 | 0.986 |
| Crop known (only that crop's classes) | 0.986 | 0.988 |

| Class | Images | Precision (all 11) | Recall (all 11) | Recall (crop known) |
|---|---|---|---|---|
| tomato_early_blight | 150 | 0.973 | 0.967 | 0.967 |
| tomato_late_blight | 225 | 0.964 | 0.956 | 0.964 |
| tomato_leaf_curl_virus | 225 | 1.000 | 0.987 | 0.987 |
| tomato_healthy | 225 | 0.978 | 1.000 | 1.000 |
| potato_early_blight | 150 | 1.000 | 1.000 | 1.000 |
| potato_late_blight | 149 | 0.987 | 0.993 | 1.000 |
| potato_healthy | 23 | 1.000 | 1.000 | 1.000 |

Confusion matrix: `confusion_test_lab.png`

## Field photos from PlantDoc, held out (strictest test)

147 images, 6 of 11 classes present.

| Setting | Accuracy | Macro-F1 |
|---|---|---|
| All 11 classes | 0.660 | 0.674 |
| Crop known (only that crop's classes) | 0.789 | 0.802 |

| Class | Images | Precision (all 11) | Recall (all 11) | Recall (crop known) |
|---|---|---|---|---|
| tomato_early_blight | 23 | 0.682 | 0.652 | 0.870 |
| tomato_late_blight | 29 | 0.800 | 0.690 | 0.862 |
| tomato_leaf_curl_virus | 22 | 0.840 | 0.955 | 0.955 |
| tomato_healthy | 18 | 0.812 | 0.722 | 0.889 |
| potato_early_blight | 30 | 0.462 | 0.400 | 0.567 |
| potato_late_blight | 25 | 0.485 | 0.640 | 0.680 |

Confusion matrix: `confusion_test_plantdoc.png`

## Field photos, held out from sources used in training (optimistic)

477 images, 8 of 11 classes present.

| Setting | Accuracy | Macro-F1 |
|---|---|---|
| All 11 classes | 0.975 | 0.975 |
| Crop known (only that crop's classes) | 0.975 | 0.975 |

| Class | Images | Precision (all 11) | Recall (all 11) | Recall (crop known) |
|---|---|---|---|---|
| tomato_early_blight | 72 | 0.986 | 0.958 | 0.958 |
| tomato_late_blight | 59 | 0.983 | 0.983 | 0.983 |
| tomato_leaf_curl_virus | 84 | 0.976 | 0.988 | 0.988 |
| tomato_healthy | 69 | 0.986 | 1.000 | 1.000 |
| paddy_blast | 31 | 0.939 | 1.000 | 1.000 |
| paddy_brown_spot | 64 | 0.939 | 0.969 | 0.969 |
| paddy_bacterial_leaf_blight | 59 | 0.982 | 0.932 | 0.932 |
| paddy_healthy | 39 | 1.000 | 0.974 | 0.974 |

Confusion matrix: `confusion_test_field_seen.png`
