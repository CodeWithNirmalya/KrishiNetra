# W1 Model: guidelines for Claude Code

Project: KrishiNetra, a crop-disease early-warning PWA. Seven-day build, five people. I own W1 (model/). Read ../README.md and ../docs/openapi.yaml first.

## Goal
A small, fast, calibrated leaf-disease classifier, exported to ONNX, with severity and a heat-map. Demo-grade, not research-grade.

## Hard rules
- Work only inside model/. Never edit api/, web/ or docs/openapi.yaml. If the contract must change, stop and tell me.
- Never commit datasets, checkpoints or .onnx files (they are gitignored). Only model/placeholder/*.onnx may be committed.
- Never hard-code secrets or absolute paths. Take paths from arguments or env.
- Small classes list: 5 to 8 crop-disease classes plus one "healthy" per crop where data allows. classes.json is the single source of class names. Never reorder it once published.
- Fine-tune pre-trained ImageNet weights (torchvision MobileNetV3). Do not train from scratch.
- Split by data source (lab PlantVillage vs field PlantDoc), never by random image alone, and never let near-duplicate images cross splits.
- Report lab and field results separately. Never claim field accuracy beyond the measured held-out numbers.
- Set seeds. Log every run's config, metrics and git commit to model/runs/ (gitignored except run summaries).
- Every export must pass a parity check: ONNX Runtime output matches PyTorch on the same images (max abs diff < 1e-3 on logits).

## I/O contract (frozen end of day 1)
- Input: RGB, 224x224, float32, NCHW, ImageNet mean/std normalisation.
- Output: logits over classes.json order (softmax and temperature scaling applied in the API).
- Input name "input", output name "logits", dynamic batch axis.
- Calibration temperature saved in model/calibration.json.

## Working style
- Small commits on branch w1/<task>. Run `ruff` or `black` if configured. Write short docstrings.
- Prefer simple, readable scripts over frameworks. CPU must be able to run inference; training may need a GPU (Kaggle or Colab).
- After each stage, tell me: what changed, the metrics, and anything that could block W2 (the API) or W4 (the app).
- Ask me before: adding heavy dependencies, changing the class list, or choosing between Grad-CAM options.

## Definition of done per gate
- Day 1: classes.json, I/O contract in model/README.md, model/placeholder/krishinetra_placeholder.onnx (random weights, correct shapes).
- Day 3: first real krishinetra.onnx plus parity check, metrics table, release notes.
- Day 5: calibration, confidence threshold, severity, heat-map working through one function `explain(image) -> {heatmap_png, severity}`.
- Day 7: final model, MODEL_CARD.md, 3 to 4 demo photos that classify consistently above threshold.
