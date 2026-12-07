# W2 - API and Data Platform
Run: `cd backend && pip install -r requirements.txt && cp .env.example .env && uvicorn app.main:app --reload --env-file .env` -> docs at /docs
Test: `python -m pytest -q` | Contract: `python export_openapi.py` -> openapi/openapi.json
Deploy (Render/HF Space): build from the repository root with `docker build -f backend/Dockerfile .`.
For local development, set `APP_ENV=development`; this explicitly enables development-only fallback
officer credentials and a development-only JWT signing key. Production must set `APP_ENV=production`,
`JWT_SECRET` (at least 32 characters), `OFFICER_USER`, and `OFFICER_PASS` using the deployment's
secret manager. Authentication returns HTTP 503 rather than using development defaults if production
configuration is incomplete.

## For W1
The adapter loads `model/krishinetra.onnx`, `model/classes.json`, and
`model/calibration.json` from the repository root. The root-context Docker build copies the same
assets to `/srv/model`. Input is 1x3x224x224 ImageNet-normalised; output is class logits.
## For W3
Tables `detections`, `clusters`, `alerts`, `push_subs` are in app/models.py (cell centre lat/lon, `simulated` flag). Use `Depends(require_officer)` from app/auth.py.
## For W4/W5
Endpoints: POST /api/v1/devices, /diagnose (multipart: image, crop, consent, device_id, lat, lon), /push/subscribe, /officer/login, DELETE /devices/{id}/data. Server snaps lat/lon to ~1 km cell; exact GPS is never stored.
Device deletion ownership and authorization are not finalized. We are waiting to confirm the farmer-client flow with W4; no new deletion authorization mechanism has been implemented. Resolve this before treating device deletion as production-ready.
