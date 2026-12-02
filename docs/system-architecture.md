<div align="center">

<img src="../assets/banner.svg" alt="KrishiNetra" width="100%"/>

# 🏗️ System Architecture

*Components, data flow, AI pipeline, API contract and privacy design.*

![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![ONNX](https://img.shields.io/badge/ONNX%20Runtime-005CED?style=flat-square&logo=onnx&logoColor=white)
![PostGIS](https://img.shields.io/badge/PostgreSQL%20%2B%20PostGIS-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![React](https://img.shields.io/badge/React%20%2B%20Vite-20232A?style=flat-square&logo=react&logoColor=61DAFB)

[🏠 README](README.md) · [📘 Overview](project-overview.md) · **🏗️ Architecture** · [🔄 Workflow](project-workflow.md)

</div>

> [!IMPORTANT]
> This is the **planned** architecture from the project documentation. Components are not yet implemented, and the database schema and environment configuration are still to be defined.

---

## 🗺️ Overall Architecture

```mermaid
flowchart TB
    subgraph Client["📱 Client: React + Vite + Tailwind (PWA)"]
        FP["Farmer PWA<br/>camera, result, i18n, speech"]
        MAP["Leaflet map, alerts feed, risk card"]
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

---

## 🧱 Component Responsibilities

| Component | Role | Tech | Owner |
|---|---|---|---|
| **Farmer PWA** | Camera capture, on-device resize, result screen, consent and village picker, Tamil/English text and speech, install prompt | React, Vite, Tailwind, vite-plugin-pwa, i18next | W4 |
| **Map, alerts, officer UI** | Outbreak map, alerts feed, risk card, push experience, officer review dashboard | Leaflet, OpenStreetMap | W5 |
| **API service** | Typed endpoints, preprocessing, model loading, advice lookup, device registration, officer login | FastAPI, Pydantic, Uvicorn | W2 |
| **ML core** | Classifier, calibrated confidence, Grad-CAM, severity, ONNX export | PyTorch or TensorFlow, MobileNetV3 or EfficientNet, ONNX Runtime | W1 |
| **Outbreak engine** | Spatial-temporal clustering, cluster lifecycle, verify endpoints, alert dispatch | scikit-learn DBSCAN, PostGIS | W3 |
| **Risk engine** | Low / Medium / High crop risk with reasons | Python rules, Open-Meteo | W3 |
| **Alerts** | Push to subscribed devices plus in-app feed | Web Push (VAPID) | W2, W3 |

---

## 🧠 AI Disease Detection Pipeline

```mermaid
flowchart LR
    IMG["📷 Leaf photo<br/>resized on device"] --> PRE["Preprocess<br/>(FastAPI)"]
    PRE --> CLS["MobileNetV3<br/>ONNX Runtime"]
    CLS --> CONF{"Calibrated confidence<br/>at or above threshold?"}
    CONF -- "No" --> RETAKE["🔁 Retake request"]
    CONF -- "Yes" --> GCAM["Grad-CAM heatmap"]
    GCAM --> SEV["Severity estimate<br/>infected area / leaf area"]
    SEV --> ADV["Tamil + English advice<br/>(pre-translated, reviewed)"]
    ADV --> OUT["✅ Result to farmer"]
```

| Stage | Detail |
|---|---|
| **Training data** | PlantVillage (main, lab-style) and PlantDoc (field validation and fine-tuning); size and licences to be confirmed by W1 |
| **Training approach** | Fine-tune pre-trained weights; field-style augmentation (Albumentations); report lab and field results separately |
| **Severity** | Colour-threshold or a small segmentation model for lesion area |
| **Serving** | Single ONNX export in FastAPI; browser inference (ONNX Runtime Web or TF.js) is a stretch |
| **Advice** | Pre-translated offline with IndicTrans2, reviewed by a native speaker; speech via browser synthesis, or Bhashini where coverage is confirmed |

---

## 🏘️ Outbreak Alert Workflow

```mermaid
sequenceDiagram
    autonumber
    actor A as Farmer A
    actor B as Farmer B (nearby)
    actor C as Farmer C (far)
    participant API as FastAPI
    participant DB as PostGIS
    participant ENG as DBSCAN engine
    actor O as Officer

    A->>API: POST /diagnose (photo, crop, grid cell, consent)
    API->>DB: Store detection (grid cell, no PII)
    B->>API: POST /diagnose (same disease)
    API->>DB: Store detection
    ENG->>DB: Same-disease cases in radius and window
    ENG->>DB: Create pending cluster
    O->>API: GET /clusters?status=pending
    O->>API: POST /clusters/{id}/verify
    API-->>A: Web Push alert
    API-->>B: Web Push alert
    Note over C: Outside radius, no alert
```

**Clustering defaults** *(configurable, to be tuned on simulated data)*: **3 distinct farmers · 5 km · 7 days**. The demo uses 2.

---

## 🧑‍💼 Officer Verification Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Pending: Cluster formed
    Pending --> Confirmed: Officer confirms
    Pending --> Dismissed: Officer dismisses
    Confirmed --> Alerted: Web Push + in-app alert in radius
    Confirmed --> RiskInput: Feeds nearby risk engine
    Dismissed --> Archived: Label kept for retraining
    Alerted --> [*]
    Archived --> [*]
```

---

## 🌦️ Risk Engine

```mermaid
flowchart LR
    C["🌾 Crop"] --> R
    W["Open-Meteo forecast<br/>humidity, temperature, rain"] --> R
    V["Verified clusters nearby"] --> R
    R{"Rule engine<br/>(cited agronomy thresholds)"} --> LOW["🟢 Low"]
    R --> MED["🟡 Medium"]
    R --> HIGH["🔴 High"]
```

Risk is shown as **advice with its reasons**. W3 cites published agronomy sources for every threshold.

---

## 🔌 API Contract

Frozen as an **OpenAPI file at the end of day 1**, so the frontend can build against mock responses.

| Endpoint | Purpose | Owner | Used by |
|---|---|---|---|
| `POST /api/v1/diagnose` | Image, crop, optional grid cell and consent → disease, confidence, severity, heatmap, advice *or* retake flag | W2 (model from W1) | W4 |
| `GET /api/v1/alerts?cell=` | Active verified alerts near a grid cell | W3 | W4, W5 |
| `GET /api/v1/risk?crop=&cell=` | Risk level with reasons | W3 | W4, W5 |
| `GET /api/v1/clusters?status=pending` | Officer review queue | W3 | W5 |
| `POST /api/v1/clusters/{id}/verify` | Confirm or dismiss a cluster | W3 | W5 |
| `POST /api/v1/push/subscribe` | Register a device for Web Push | W2 | W4 |

**Demo additions:** `POST /api/v1/devices` · `POST /api/v1/officer/login` · `POST /api/v1/clusters/run`

---

## 🔐 Data and Privacy Design

| Stored per detection | Never stored with detections |
|---|---|
| Crop, disease, confidence, severity | Names |
| Grid cell (~1 km), time | Phone numbers |
| Consent flag | Accounts |
| Random device ID | Exact coordinates |

- Photos are stored only with consent and can be deleted by the user.
- PostGIS powers spatial queries for clusters and radius alerts.
- Simulated detections (generated by W3) are labelled as simulated everywhere shown.

---

## 🚀 Hosting and Quality

| Area | Plan |
|---|---|
| **Frontend hosting** | Vercel or Netlify (free tier, HTTPS) |
| **API hosting** | Render or a Hugging Face Space (free tiers may sleep when idle) |
| **Testing** | pytest (backend), Lighthouse (PWA and performance) |
| **CI** | GitHub Actions |

> Open-Meteo and map-tile terms should be checked before launch.

---

<div align="center">

[← 📘 Project Overview](project-overview.md) · **Next:** [🔄 Project Workflow →](project-workflow.md)

</div>
