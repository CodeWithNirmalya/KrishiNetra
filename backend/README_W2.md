# W2 - API and Data Platform
Run: `cd backend && pip install -r requirements.txt && cp .env.example .env && uvicorn app.main:app --reload` -> docs at /docs
Test: `python -m pytest -q` | Contract: `python export_openapi.py` -> openapi/openapi.json
Deploy (Render/HF Space): Dockerfile; set env vars from .env.example.

## For W1
Drop `models/krishinetra.onnx` + `models/labels.json` (list of "Crop___Disease" names). Input 1x3x224x224 ImageNet-normalised, output logits.
Optional `ml/explain.py: heatmap(PIL_image, class_idx)->PNG bytes` fills `heatmap_b64`. Until then the API runs a labelled STUB (`model:"stub"`).
## For W3
Tables `detections`, `clusters`, `alerts`, `push_subs` are in app/models.py (cell centre lat/lon, `simulated` flag). Use `Depends(require_officer)` from app/auth.py.
## For W4/W5
Endpoints: POST /api/v1/devices, /diagnose (multipart: image, crop, consent, device_id, lat, lon), /push/subscribe, /officer/login, DELETE /devices/{id}/data. Server snaps lat/lon to ~1 km cell; exact GPS is never stored.
