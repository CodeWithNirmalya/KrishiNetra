<div align="center">

<img src="assets/h_banner.svg" alt="KrishiNetra – From a leaf diagnosis to an early community warning." width="100%"/>

<br/>

**An AI-powered, English-first crop disease detection and early-warning platform.**
*Every diagnosis becomes a warning for the farmers around it.*

<br/>

![Status](https://img.shields.io/badge/status-proposed%20%2F%20in%20planning-f59e0b?style=for-the-badge)
![License](https://img.shields.io/badge/license-TBD-lightgrey?style=for-the-badge)
![PWA](https://img.shields.io/badge/PWA-installable-059669?style=for-the-badge&logo=pwa&logoColor=white)
![Languages](https://img.shields.io/badge/English-i18next%20ready-047857?style=for-the-badge)

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch%20%7C%20TensorFlow-EE4C2C?style=flat-square&logo=pytorch&logoColor=white)
![ONNX](https://img.shields.io/badge/ONNX%20Runtime-005CED?style=flat-square&logo=onnx&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL%20%2B%20PostGIS-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind%20CSS-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![Leaflet](https://img.shields.io/badge/Leaflet-199900?style=flat-square&logo=leaflet&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white)

[About](#-about-krishinetra) · [Problem](#-the-problem) · [Approach](#-our-approach) · [Features](#-key-features) · [Architecture](#-system-architecture) · [Stack](#-technology-stack) · [API](#-api-overview) · [Setup](#-installation-and-setup) · [Team](#-team-and-workstreams) · [Roadmap](#-development-roadmap)

</div>

> [!IMPORTANT]
> **Project status: proposed / in planning.** This README is derived from the KrishiNetra project documentation (dated 2 Dec 2026). Everything below describes the **planned design**. Nothing here should be read as already implemented, and no accuracy figures, user numbers or deployment URLs exist yet. Items are tagged **Core**, **Stretch** or **Out of scope** throughout.

<img src="assets/divider.svg" width="100%" alt=""/>

## 🌱 About KrishiNetra

KrishiNetra is a web app that farmers install from their browser, and that agricultural extension officers use through a review dashboard. It wraps crop-disease **image detection** with three extra layers: **community outbreak alerts**, **weather-driven early risk**, and **officer verification**.

| | |
|---|---|
| 🎯 **Idea** | Plain image-based detection is already saturated, so detection is our *core*, not our *product*. The value is what is built around it. |
| 📱 **Product** | Installable, offline-capable PWA in English (more Indian languages planned later), backed by a FastAPI service and a lightweight CNN. |
| 👥 **Team and plan** | Five members (three backend, two frontend) in five workstreams, planned over one week with four delivery gates. |

---

## 🚨 The Problem

Plant pests and diseases destroy **up to 40%** of global crop production every year and cost the global economy **over USD 220 billion** ([FAO](https://www.fao.org/plant-production-protection/about/)). For a smallholder farmer, four things make that loss hard to avoid:

| | Barrier | What it means |
|---|---|---|
| ⏳ | **Late detection** | Symptoms are often noticed only after the disease has spread across a field. |
| 🎲 | **Guesswork** | Farmers who suspect but cannot confirm a disease often spray whatever is available ([Harvard D3](https://d3.harvard.edu/platform-digit/submission/plantix-bringing-crop-science-machine-learning-to-millions/index.html)). |
| 🏝️ | **Isolation** | A farmer cannot see an outbreak building two villages away; warnings travel by word of mouth, if at all. |
| 🔌 | **Access barriers** | Advice in an unfamiliar language, or an app needing a steady connection, goes unused. *This is a design assumption we plan to validate with users.* |

---

## 💡 Our Approach

Image diagnosis and crowd-sourced alerts both exist already ([Plantix](https://www.gsma.com/solutions-and-impact/connectivity-for-good/mobile-for-development/programme/agritech/detecting-and-managing-crop-pests-and-diseases-with-ai-insights-from-plantix/), [xarvio Scouting](https://xarvio-itl02.basf.com/ca/en/products/scouting/disease-identification.html), a [cassava surveillance pilot in Uganda](https://arxiv.org/abs/1908.04237)). We target **five gaps** in what those sources state.

> [!NOTE]
> "Not stated" means the page we reviewed does not mention a feature, not that it is absent. We will confirm these gaps by testing the apps before claiming them in the final report.

| # | Gap in reviewed sources | KrishiNetra's response | Layer |
|:-:|---|---|---|
| 1 | Village-level alerts that reach *farmers* (Plantix tracks to district level; taluka-level alerts go to business field agents) | Village-grid alerts delivered to farmers | Community alerts |
| 2 | Farmer-facing, weather-linked preventive risk | Per-crop risk from forecast + nearby confirmed cases | Weather early risk |
| 3 | Expert review before an alert is sent | Extension-officer review of every cluster; false-alarm rate measured | Officer verification |
| 4 | Offline-first use | PWA with cached app shell (on-device model is a stretch goal) | Delivery |
| 5 | Published reliability (accuracy cited without lab-vs-field split) | Accuracy reported separately for lab and field images, with calibrated confidence | Detection core |

### Key differentiators

- 🔍 **Detection with honesty** – calibrated confidence; low confidence triggers a *retake prompt* instead of a wrong answer.
- 🏘️ **Community-first** – consented, coarsely located detections are clustered into outbreaks.
- 🌦️ **Preventive, not just reactive** – risk is shown *before* symptoms appear.
- 🧑‍🌾 **Human in the loop** – no wide alert goes out without an officer's decision.
- 🗣️ **English-first, multilingual-ready** – built in English; the i18next setup lets us add major Indian languages later (languages to be decided).
- 🔒 **Privacy by design** – ~1 km grid cell only; no names, phone numbers or exact coordinates.

<img src="assets/divider.svg" width="100%" alt=""/>

## ✨ Key Features

> All features below are **planned**. Scope tags come from the project documentation.

| Feature | What it does | Scope |
|---|---|---|
| 🍃 **AI crop disease detection** | MobileNetV3 classifier returns disease class from a leaf photo | Core |
| 📊 **Confidence and severity** | Calibrated confidence; severity = infected area as a share of leaf area | Core |
| 🔥 **Grad-CAM heatmaps** | Visual explanation of which leaf regions drove the decision | Core |
| 🏘️ **Community outbreak clustering** | DBSCAN groups same-disease cases close in space and time | Core |
| 🌦️ **Weather-driven early risk** | Rule-based Low / Medium / High risk from crop, Open-Meteo forecast and verified clusters | Core |
| 🧑‍💼 **Officer verification** | Officers confirm or dismiss each cluster before a wide alert | Core |
| 🗣️ **English interface, multilingual-ready** | English UI and advice; i18next structure so other languages can be added | Core |
| 🌐 **Major Indian languages** | Translated interface and advice, languages to be decided | Stretch |
| 📲 **Installable PWA, offline shell** | Manifest + Workbox service worker; cached app shell | Core |
| 🧠 On-device inference | ONNX Runtime Web or TF.js in the browser | Stretch |
| 🔁 Retraining from verified labels | Officer-confirmed labels feed model updates | Stretch |
| 📈 Learned risk model | Replace rule engine with a trained model | Stretch |

**For farmers:** photograph a leaf → diagnosis, confidence, severity, heatmap → read advice in English → see nearby confirmed outbreaks on a map → get crop risk for the coming days → receive alerts when a cluster forms nearby.

**For officers:** review incoming clusters with photos and heatmaps → confirm or dismiss → send the verified alert to the affected area.

<!-- Recommended: add feature illustrations in assets/features/ and a table of images here -->

---

## 🧭 How KrishiNetra Works

### Farmer journey

```mermaid
journey
    title A farmer's journey through KrishiNetra (planned)
    section Diagnose
      Open installed app: 5: Farmer
      Photograph a leaf: 5: Farmer
      Get disease, severity, advice in English: 5: Farmer
    section Contribute
      Consent and share ~1 km grid cell: 4: Farmer
      Detection joins outbreak engine: 3: System
    section Warn
      Officer verifies the cluster: 4: Officer
      Alert reaches nearby farmers: 5: Farmer
      Risk card keeps updating from forecast: 4: System
```

### Six-stage pipeline

| Stage | What happens | Workstream |
|---|---|---|
| **1. Capture** | PWA opens the camera, resizes the photo on-device, sends it with the crop and (with consent) a coarse grid cell from a village or map-pin picker | W4 |
| **2. Diagnose** | FastAPI preprocesses; MobileNetV3 returns disease + calibrated confidence. Below threshold → retake request. Otherwise adds Grad-CAM, severity, and English advice | W1, W2 |
| **3. Store** | Saves crop, disease, confidence, severity, grid cell, time, consent flag; **no name, phone or account**, only a random device ID | W2 |
| **4. Cluster** | DBSCAN per disease over space and time, on each new detection, on a schedule, and on demand for demos | W3 |
| **5. Verify and alert** | Cluster enters officer queue; on confirmation Web Push and in-app alerts go to subscribed farmers inside the radius; on dismissal the cluster is archived and the label kept for retraining | W3, W5 |
| **6. Risk** | Rule engine combines crop, Open-Meteo forecast (humidity, temperature, rain) and nearby verified clusters into Low / Medium / High. Thresholds cite published agronomy sources | W3 |

---

## 🏗️ System Architecture

```mermaid
flowchart TB
    subgraph Client["📱 Client — React + Vite + Tailwind (PWA)"]
        FP["Farmer PWA<br/>camera, result, i18n"]
        MAP["Leaflet map + alerts feed + risk card"]
        OD["Officer dashboard"]
        SW["Service worker (Workbox)<br/>cached app shell"]
    end

    subgraph API["⚙️ FastAPI service (Pydantic, Uvicorn)"]
        DX["/diagnose"]
        CL["/clusters, /alerts"]
        RK["/risk"]
        PS["/push/subscribe"]
    end

    subgraph ML["🧠 ML core"]
        ONNX["ONNX Runtime<br/>MobileNetV3 classifier"]
        GC["Grad-CAM + severity"]
    end

    subgraph Jobs["⏱️ Scheduled jobs (APScheduler or cron worker)"]
        DB1["DBSCAN clustering<br/>scikit-learn"]
        RE["Rule-based risk engine"]
    end

    DBS[("🗄️ PostgreSQL + PostGIS<br/>SQLite in early dev")]
    OM["🌦️ Open-Meteo API"]
    WP["🔔 Web Push (VAPID)"]

    FP --> DX
    MAP --> CL
    MAP --> RK
    OD --> CL
    FP --> PS
    SW -.-> FP
    DX --> ONNX --> GC
    DX --> DBS
    CL <--> DBS
    DB1 <--> DBS
    RE <--> DBS
    RE --> OM
    DB1 --> CL
    CL --> WP --> FP
```

### Farmer-to-farmer outbreak alert workflow

```mermaid
sequenceDiagram
    autonumber
    actor A as Farmer A (village 1)
    actor B as Farmer B (nearby village)
    actor C as Farmer C (far village)
    participant API as FastAPI
    participant DB as PostGIS
    participant ENG as DBSCAN engine
    actor O as Extension officer

    A->>API: POST /diagnose (photo, crop, grid cell, consent)
    API->>DB: Store detection (grid cell, no PII)
    B->>API: POST /diagnose (same disease)
    API->>DB: Store detection
    ENG->>DB: Query same-disease cases in radius and window
    ENG->>DB: Create pending cluster
    O->>API: GET /clusters?status=pending
    O->>API: POST /clusters/{id}/verify (confirm)
    API-->>A: Web Push alert
    API-->>B: Web Push alert
    Note over C: Outside the radius, so no alert
```

### Officer verification process

```mermaid
stateDiagram-v2
    [*] --> Pending: Cluster formed (min. distinct farmers in radius and window)
    Pending --> Confirmed: Officer confirms
    Pending --> Dismissed: Officer dismisses
    Confirmed --> Alerted: Web Push + in-app alert to farmers in radius
    Confirmed --> RiskInput: Feeds nearby risk engine
    Dismissed --> Archived: Archived; label kept for retraining
    Alerted --> [*]
    Archived --> [*]
```

---

## 🧠 AI / ML Pipeline

```mermaid
flowchart LR
    IMG["📷 Leaf photo<br/>resized on device"] --> PRE["Preprocess<br/>(FastAPI)"]
    PRE --> CLS["MobileNetV3<br/>ONNX Runtime"]
    CLS --> CONF{"Calibrated confidence<br/>≥ threshold?"}
    CONF -- "No" --> RETAKE["🔁 Ask for a better photo"]
    CONF -- "Yes" --> GCAM["Grad-CAM heatmap"]
    GCAM --> SEV["Severity estimate<br/>infected area / leaf area"]
    SEV --> ADV["English advice<br/>(curated, reviewed)"]
    ADV --> OUT["✅ Result to farmer"]
```

**Training and data plan**

| Source | Used for | Note |
|---|---|---|
| PlantVillage | Main training set (lab-style leaf images) | Dataset size and licence to be confirmed by W1 before use |
| PlantDoc | Field-condition validation and fine-tuning | Smaller, real-world images; to be confirmed by W1 |
| Open-Meteo forecast API | Humidity, temperature, rain for the risk engine | Terms of use to be checked |
| **Simulated detections** | Demonstrating and tuning outbreak clustering | ⚠️ **Generated by W3 and labelled as simulated everywhere it is shown** |

- Train/fine-tune with **field-style augmentation (Albumentations)**; train on lab images, validate on field images, **report both**.
- Severity via colour-threshold or a small segmentation model for lesion area.
- With a seven-day plan, W1 **fine-tunes pre-trained weights** rather than training from scratch.
- Export once to **ONNX** for server inference (browser inference is a stretch goal).

---

## 🧰 Technology Stack

Every choice is free or open-source.

| Layer | Choice | Why |
|---|---|---|
| **Model training** | PyTorch or TensorFlow, MobileNetV3 or EfficientNet, Albumentations | Small, fast models that can later run on a phone |
| **Explainability / severity** | Grad-CAM; colour-threshold or small segmentation model | Shows what drove the decision and how bad it is |
| **Model serving** | ONNX Runtime in FastAPI; ONNX Runtime Web or TF.js (stretch) | One exported model for server and browser |
| **Backend API** | FastAPI, Pydantic, Uvicorn | Typed endpoints, auto-generated OpenAPI |
| **Database** | PostgreSQL + PostGIS (SQLite for early dev) | Spatial queries for clusters and radius alerts |
| **Clustering and risk** | scikit-learn DBSCAN; Python rule engine; Open-Meteo | Transparent, tunable, no training data needed |
| **Jobs** | APScheduler or cron-triggered worker | Periodic clustering and risk refresh |
| **Alerts** | Web Push (VAPID) + in-app feed | Works with an installed PWA, no app store |
| **Frontend** | React, Vite, Tailwind CSS, vite-plugin-pwa (Workbox) | Installable, offline-capable shell |
| **Map** | Leaflet + OpenStreetMap tiles | Free, lightweight |
| **Language** | i18next, English first; other Indian languages added later (translation tooling such as IndicTrans2 to be evaluated then) | Ready for more languages without rewriting the UI |
| **Hosting** | Vercel or Netlify (app); Render or Hugging Face Space (API) | Free tiers, HTTPS by default |
| **Quality** | pytest, Lighthouse, GitHub Actions | Automated checks and PWA audit |

> Open-Meteo and map-tile terms must be checked before launch.

---

## 🔌 API Overview

The contract is **frozen as an OpenAPI file at the end of day 1**, so the frontend can build against mock responses while the backend is developed.

| Endpoint | Purpose | Backend owner | Used by |
|---|---|---|---|
| `POST /api/v1/diagnose` | Image, crop, optional grid cell and consent in → disease, confidence, severity, heatmap, advice *or* retake flag | W2 (model from W1) | W4 |
| `GET /api/v1/alerts?cell=` | Active verified alerts near a grid cell | W3 | W4, W5 |
| `GET /api/v1/risk?crop=&cell=` | Risk level with the reasons behind it | W3 | W4, W5 |
| `GET /api/v1/clusters?status=pending` | Officer review queue | W3 | W5 |
| `POST /api/v1/clusters/{id}/verify` | Officer confirms or dismisses a cluster | W3 | W5 |
| `POST /api/v1/push/subscribe` | Registers a device for Web Push | W2 | W4 |

**Demo additions:** `POST /api/v1/devices` (random device ID + village), `POST /api/v1/officer/login`, `POST /api/v1/clusters/run` (clustering on demand).

**Farmer accounts and live alerts** (`backend/app/accounts.py`):

| Endpoint | Purpose |
|---|---|
| `POST /api/v1/auth/register`, `POST /api/v1/auth/login` | Farmer account with email and password; returns a farmer token |
| `POST /api/v1/auth/google` | Optional Google sign-in (needs `GOOGLE_CLIENT_ID`) |
| `GET /api/v1/me`, `GET /api/v1/me/diagnoses` | The signed-in farmer and the results they chose to share |
| `PUT /api/v1/me/location` | Saves the farm's location; only the ~1 km grid cell is kept |
| `GET /api/v1/me/alerts`, `GET /api/v1/me/alerts/stream` | Confirmed outbreaks within 5 km of the farm; the stream pushes a new one the moment an officer confirms it |
| `GET /api/v1/clusters/stream` | Officer dashboard live updates when a cluster forms, grows or is decided |

`POST /api/v1/diagnose` accepts the farmer token as `Authorization: Bearer …`; a shared result then uses the farm location saved on the account, and new cases are grouped into clusters straight away.

---

## 🔐 Database and Data Privacy

Each stored detection holds: **crop, disease, confidence, severity, grid cell (~1 km), time, consent flag**, and a **random device ID**.

| Principle | Design |
|---|---|
| 📍 **Opt-in location** | Stored only as a ~1 km grid cell; no exact coordinates |
| 🙈 **No personal identifiers** | No names, phone numbers or accounts kept with detections |
| 🖼️ **Photos with consent** | Stored only with consent; user can delete them |
| ⚖️ **Advice, not a guarantee** | Every result shows confidence and a prompt to confirm serious cases with a local officer |
| 🧪 **Simulated data labelled** | Always marked as simulated wherever shown |

PostGIS provides spatial queries for clustering and radius alerts. The full schema is a W2 deliverable and is **not yet defined**.

---

## 📁 Project Directory Structure

> [!NOTE]
> **Proposed structure.** No repository layout was provided in the documentation. Treat this as a suggestion to adapt, not a description of existing code.

```text
krishinetra/
├── assets/                  # README visuals (banner, features, demo GIFs)
├── backend/
│   ├── app/                 # FastAPI app (routers, schemas, services)
│   ├── ml/                  # training, Grad-CAM, severity, ONNX export (W1)
│   ├── outbreak/            # DBSCAN, cluster lifecycle, simulator (W3)
│   ├── risk/                # Open-Meteo client + rule engine (W3)
│   ├── data/advice/         # English advice dataset (W2)
│   └── tests/               # pytest
├── frontend/
│   ├── src/                 # React app: PWA, map, alerts, officer dashboard
│   ├── public/              # manifest, icons
│   └── locales/             # i18next ta / en
├── openapi/                 # frozen API contract
├── docs/                    # evaluation report, model card, threshold references
├── .github/workflows/       # CI (GitHub Actions)
├── LICENSE                  # placeholder until decided
└── README.md
```

---

## 🚀 Installation and Setup

> [!WARNING]
> No repository code, package manifests or environment files were available when this README was written, so **exact commands and configuration are not specified**. Fill in the placeholders as the code lands.

**Planned prerequisites** (from the documented stack)

- Python (version: `TBD`) and a virtual environment
- Node.js (version: `TBD`) and a package manager
- PostgreSQL with the PostGIS extension (SQLite acceptable for early development)
- Chrome for demos (Web Push does not work in incognito or guest mode)

**Placeholders**

```bash
# 1. Clone
git clone <REPOSITORY_URL>
cd <REPOSITORY_DIRECTORY>

# 2. Backend  (commands TBD by W2)
# - create environment, install dependencies
# - configure database connection  -> <DATABASE_URL>
# - configure Web Push VAPID keys  -> <VAPID_PUBLIC_KEY>, <VAPID_PRIVATE_KEY>
# - place exported ONNX model      -> <MODEL_PATH>  (delivered by W1)
# - run API with Uvicorn

# 3. Frontend  (commands TBD by W4/W5)
# - install dependencies
# - set API base URL               -> <API_BASE_URL>
# - run Vite dev server
```

**Environment variables:** not yet defined. Never commit real credentials; use `.env` files excluded by `.gitignore`.

### Running the whole app

One React app in `frontend/` serves everything: the landing page at `/`, the farmer app at `/farmer`, and the officer pages at `/officer`, `/dashboard`, `/map` and `/alerts-risk`.

```powershell
# Backend (W2 + W3), from the repository root
Set-Location backend
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:APP_ENV = 'development'   # dev officer login officer / officer123; see backend/.env.example for the rest
uvicorn app.main:app --port 8000

# Frontend, in a second terminal
Set-Location frontend
npm ci
npm run dev                   # http://localhost:5173, proxies /api to port 8000
```

Optional settings: `GOOGLE_CLIENT_ID` (backend) and `VITE_GOOGLE_CLIENT_ID` (frontend `.env.local`) show the Google sign-in button; `W3_DEMO_MODE=1` lowers the outbreak threshold to 2 cases from 2 farmers, so a small test group can form a cluster. No simulated data is used anywhere in the app.

**Farmer app.** Farmers register or log in with the backend (email and password, or Google). Each browser tab keeps its own session, so several farmers can be tested side by side. A farmer sets the farm location by picking a test village (Farmer A, Farmer B 2 km away, Farmer C 36 km away) or with GPS; the server keeps only the ~1 km cell. A diagnosis shows the disease, confidence, advice and the Grad-CAM heat-map over the farmer's photo. With sharing on, diseased results go to the outbreak engine.

**Officer side.** Officers sign in with the W2 officer login. The dashboard updates live as farmers' scans form clusters. Confirming a cluster sends the warning at once to every farmer whose farm is within 5 km; it appears in their Alerts screen and as a notice if the app is open.

---

## 🎬 Demo Workflow

The demo is a **live end-to-end run with test users, not a field validation**. Four sessions run side by side: Farmer A and Farmer B in two nearby villages, Farmer C in a far village, and the officer.

```mermaid
flowchart LR
    S1["1 · Farmer A photographs a leaf<br/>gets diagnosis, severity, advice"] --> S2["2 · Farmer B submits the same disease<br/>from a nearby village"]
    S2 --> S3["3 · Clustering runs<br/>pending cluster in officer queue"]
    S3 --> S4["4 · Officer confirms"]
    S4 --> S5["5 · A and B receive push alert"]
    S5 --> S6["6 · Farmer C (far village)<br/>receives nothing"]
    S6 --> S7["7 · Risk card shows<br/>preventive level for the area"]
```

**Setup checklist**

- Three villages with distances checked in PostGIS: A and B ≈ 2 km apart, C ≥ 20 km away (outside the 5 km radius).
- Three Chrome profiles for farmers; Edge, Firefox or a phone for the officer.
- Each farmer picks a village in the app; all three subscribe to push.
- Demo cluster rule of **2 distinct farmers**, stated aloud. Two leaf photos pre-tested to classify as the same disease above the confidence threshold.
- Notification permission granted, OS focus mode off, API warmed up or run on localhost.
- **Fallback:** in-app alert feed if push fails.

**Known demo risks:** misclassification of real photos by a lab-trained model, free hosting sleeping when idle, and push needing browser permission.

| Visual | Path (placeholder) |
|---|---|
| End-to-end demo GIF | `assets/demo/end-to-end.gif` *(to be recorded)* |
| Diagnosis screen | `assets/screenshots/diagnosis.png` *(to be captured)* |
| Outbreak map | `assets/screenshots/outbreak-map.png` *(to be captured)* |
| Officer dashboard | `assets/screenshots/officer-dashboard.png` *(to be captured)* |

---

## 📏 Model Evaluation and Success Metrics

> [!CAUTION]
> **All values below are targets and measurement plans, not results.** No accuracy, F1, precision or recall has been achieved or measured yet.

**What we will measure**

| Component | Metric | Owner |
|---|---|---|
| Classifier | Accuracy, macro-F1, confusion matrix, **reported separately for lab and field images** | W1 |
| Confidence | Calibration error; accuracy on accepted vs. retake-requested photos | W1 |
| Severity | Error against a small hand-annotated set | W1 |
| Outbreak engine | Precision and recall on **simulated** outbreaks; time from last case to alert | W3 |
| Officer verification | Share of clusters dismissed as false alarms | W3, W5 |
| PWA | Lighthouse PWA and performance scores; installs and works offline | W4 |

**Success targets**

| Area | Target | Evidence | Owner |
|---|---|---|---|
| Model quality | Lab and field accuracy reported separately, gap stated | Evaluation report, confusion matrices | W1 |
| Reliability | Low-confidence photos rejected, not misdiagnosed | Accepted vs. rejected accuracy | W1 |
| Outbreak engine | Two nearby farmers trigger a cluster, officer confirms, both alerted, distant third not | Precision/recall on simulated scenarios | W3 |
| Verification | Every wide alert passes an officer decision | Review log, dismissal rate | W3, W5 |
| Installability | Installs from browser; shell works offline | Lighthouse audit, offline test | W4 |
| Language | Core screens and advice in English, i18next structure in place for later languages | Translation checklist | W4 |
| End to end | One scenario from photo to alert on a phone | Recorded demo | All |

**Cluster defaults (configurable, to be tuned on simulated data):** 3 cases · 5 km · 7 days (demo: 2 cases).

---

## 👥 Team and Workstreams

Five members, one workstream each, three backend (W1–W3) and two frontend (W4–W5). Each member reviews one neighbouring workstream's pull requests.

| Workstream | Track | Owner | Responsibilities | Deliverables |
|---|---|---|---|---|
| **W1** ML Core | Backend | Member 1: `<name>` | Prepare data; train MobileNetV3 with field-style augmentation; calibrate confidence; Grad-CAM and severity; ONNX export; evaluation | Exported model, evaluation report, model card |
| **W2** API and Data Platform | Backend | Member 2: `<name>` | FastAPI and `/diagnose`; database and grid-cell privacy rules; load W1 model; English advice; push subscription; device registration, officer login; deployment, CI; OpenAPI contract | Running API, schema, advice dataset, OpenAPI file |
| **W3** Outbreak, Risk and Alerts | Backend | Member 3: `<name>` | Simulated detections; DBSCAN and cluster lifecycle; verify endpoints; Open-Meteo risk engine with cited thresholds; alert dispatch; on-demand clustering | Cluster and risk services, simulator, threshold references |
| **W4** Farmer PWA | Frontend | Member 4: `<name>` | App shell, manifest, service worker; camera capture; result screen; English text with i18next structure; consent screen with village picker; install prompt; Lighthouse tuning | Installable PWA, offline shell, translations |
| **W5** Map, Alerts and Officer Dashboard | Frontend | Member 5: `<name>` | Shared design system; Leaflet map; alerts feed and risk card; push experience; officer dashboard; role and village switcher; mock API server | Map and alerts views, officer dashboard, mock server |

### Workstream interactions

```mermaid
flowchart LR
    W1["W1 · ML Core"] -- "ONNX model<br/>(end of day 3)" --> W2["W2 · API and Data Platform"]
    W2 -- "frozen OpenAPI + mock server<br/>(end of day 1)" --> W4["W4 · Farmer PWA"]
    W2 -- "frozen OpenAPI + mock server<br/>(end of day 1)" --> W5["W5 · Map, Alerts, Officer UI"]
    W2 -- "deployed API, HTTPS, CORS<br/>(start of day 4)" --> W4
    W3["W3 · Outbreak, Risk, Alerts"] -- "cluster + risk endpoints,<br/>simulated data (midday day 4)" --> W5
    W3 -. "shares database with" .- W2
    W4 -- "integrated build<br/>(start of day 6)" --> ALL(["End-to-end testing · all"])
    W5 -- "integrated build<br/>(start of day 6)" --> ALL
```

**Review pairs:** W1 ↔ W2 · W3 ↔ W2 · W4 ↔ W5. **Shared:** 15-minute daily stand-up, a short demo at each gate, report sections written by each owner, joint final demo and pitch video on days 6–7.

---

## 🗺️ Development Roadmap

Backend and frontend run in parallel for **one week** and meet at an integrated build. The start date is set when the team confirms the milestone deadline.

| Gate | When | Passes when | Status |
|---|---|---|---|
| **G1** OpenAPI frozen | End of day 1 | Contract published, mock server runs, DB schema migrated | ⬜ Planned |
| **G2** First model in API | End of day 3 | `/diagnose` returns real ONNX predictions; baseline lab and field accuracy recorded | ⬜ Planned |
| **G3** Integrated build | End of day 5 | PWA, map and officer dashboard run against the deployed API with live test-user detections | ⬜ Planned |
| **G4** Final demo | End of day 7 | End-to-end scenario passes; evaluation report, docs and pitch video done | ⬜ Planned |

> With seven days, stretch goals (on-device model, additional Indian languages) are dropped unless a gate finishes early.

---

## 🔭 Future Enhancements

These are **stretch or post-project** ideas, not commitments.

- 🧠 On-device inference (ONNX Runtime Web or TF.js) for fully offline diagnosis
- 🔁 Retraining from officer-verified labels
- 📈 A learned risk model replacing rule-based thresholds
- 🌐 Translated interface and advice in major Indian languages (to be decided), with voice where coverage is confirmed
- 🔌 Plugging **real** farmer data into the outbreak pipeline, which is designed to accept it later
- 🧪 Field validation with real users and extension officers

**Out of scope:** pesticide sales, hardware sensors, a native mobile app.

---

## ⚖️ Ethical Considerations and Limitations

| Risk | Likelihood / impact | Mitigation | Owner |
|---|---|---|---|
| Accuracy drops from lab to field photos | High / High | Field-style augmentation, PlantDoc validation, report both, retake on low confidence | W1 |
| No real users feed outbreak alerts during the project | High / Medium | Live demo with test users; simulated data always labelled; real data can plug in later | W3 |
| False alarms erode trust | Medium / High | Officer verification before wide alerts; track dismissal rate | W3, W5 |
| Weather rules oversimplify disease risk | Medium / Medium | Show risk as advice with reasons; cite agronomy sources for every threshold | W3 |
| Wrong or unsuitable advice, especially once translated into other languages | Medium / High | Review with an agriculture extension source; "confirm with your local officer" note | W2 |
| Model too large or slow for phones | Medium / Medium | MobileNetV3, quantisation, server inference by default | W1, W4 |
| Integration slips on day 5 | Medium / High | Frozen contract and mock server on day 1; demo at each gate | W2, W5 |

**Honest limitations**

- This is a **project proposal**; there is no field validation.
- Models trained mostly on lab images may misclassify real field photos.
- Outbreak clustering will be demonstrated with test users and **simulated data**, not live farm data.
- KrishiNetra gives **advice, not guarantees**; serious cases should be confirmed with a local agriculture officer.

---

## 🤝 Contributing

> Contribution process is **not yet formalised**; the following reflects the team's documented working practice.

1. Pick or be assigned a workstream (W1–W5).
2. Branch from the default branch and keep changes scoped to your workstream.
3. Open a pull request; it needs **one reviewer from a neighbouring workstream** (W1↔W2, W3↔W2, W4↔W5).
4. Build against the **frozen OpenAPI contract**; propose contract changes openly.
5. Label any simulated data as simulated.
6. Add tests (pytest for backend; Lighthouse checks for the PWA) once CI is in place.

A `CONTRIBUTING.md` and `CODE_OF_CONDUCT.md` are recommended as the repository matures.

---

## 🙏 Acknowledgements and References

Pages opened on 2 December 2026.

- [FAO — Plant Production and Protection](https://www.fao.org/plant-production-protection/about/): crop-loss and economic-cost figures
- [GSMA — Plantix insights](https://www.gsma.com/solutions-and-impact/connectivity-for-good/mobile-for-development/programme/agritech/detecting-and-managing-crop-pests-and-diseases-with-ai-insights-from-plantix/): coverage, languages, district-level outbreak tracking
- [Plantix Crop Insights](https://plantix.net/en/plantix-intelligence/crop-insights/): business dashboard and taluka-level alerts
- [xarvio Scouting](https://xarvio-itl02.basf.com/ca/en/products/scouting/disease-identification.html): disease identification and community radar
- [Cassava surveillance, Uganda (arXiv)](https://arxiv.org/abs/1908.04237): 76-week crowdsourcing pilot
- [Harvard D3 — Plantix](https://d3.harvard.edu/platform-digit/submission/plantix-bringing-crop-science-machine-learning-to-millions/index.html): farmer spraying behaviour
- [IndicTrans2 (AI4Bharat)](https://github.com/AI4Bharat/IndicTrans2) and Bhashini: candidate translation and voice layer for future languages
- Datasets: PlantVillage, PlantDoc · Services: Open-Meteo, OpenStreetMap

---

## 📄 License

**License: `TBD`.** No license has been specified yet. Add a `LICENSE` file and update the badge at the top before accepting outside contributions. Check the licences of PlantVillage, PlantDoc, Open-Meteo and map tiles before use.

<div align="center">

<img src="assets/divider.svg" width="100%" alt=""/>

**KrishiNetra** · *From a leaf diagnosis to an early community warning.* 🌿

</div>
