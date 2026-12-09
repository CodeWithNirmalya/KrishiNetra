# KrishiNetra Farmer PWA

Vite/React/TypeScript implementation of the W4 farmer-facing Progressive Web App.

## Run

```powershell
npm install
npm run dev
```

Set `VITE_API_BASE_URL` from `.env.example` to the W2 API origin. Do not commit a real `.env`.

The implemented farmer experience also includes local demo farmer registration/login, dashboard, diagnosis history, notifications, farmer profile editing, and demo device registration. These local features use `localStorage`; they are not a substitute for W2 authentication or device-registration APIs.

## Contracts and assumptions

The repository had no existing W2 OpenAPI file or frontend/API convention. The W4 diagnosis service assumes:

- Endpoint: `POST /api/v1/diagnose`
- Multipart fields: `image`, `crop`, `consent`, and optional `grid_cell`
- Response fields: `disease` or `disease_class`, `confidence` or `calibrated_confidence`, `severity`, `heatmap_url` or `gradcam_heatmap`, `advice` or `curated_advice`, and `retake_required` or `low_confidence`

These assumptions are isolated in `src/services/diagnosisApi.ts`. Replace or update them against the frozen W2 contract when available. No real mock server or W5 integration was present.

## Privacy and image behavior

- Location sharing is off by default.
- Village choices supply demo coarse-grid identifiers only; browser geolocation and exact coordinates are never requested.
- Consent and village choice are stored locally. Revocation is available on the home screen.
- Photos are resized to a maximum dimension of 1600 px at JPEG quality 0.82 before submission.
- The service worker precaches the app shell only and excludes diagnosis API responses and image submissions.

## Validation

```powershell
npm test
npm run lint
npm run build
```

The app shell, manifest, service worker, and install/update experiences are included. Diagnosis requires network connectivity; on-device diagnosis is not implemented.
