<div align="center">

<img src="../assets/banner.svg" alt="KrishiNetra" width="100%"/>

# 🔄 Project Workflow

*How the team builds KrishiNetra: workstreams, hand-offs, gates and the live demo.*

![Team](https://img.shields.io/badge/team-5%20members-059669?style=flat-square)
![Plan](https://img.shields.io/badge/timeline-7%20days%20%C2%B7%204%20gates-047857?style=flat-square)
![Status](https://img.shields.io/badge/status-planned-f59e0b?style=flat-square)

[🏠 README](README.md) · [📘 Overview](project-overview.md) · [🏗️ Architecture](system-architecture.md) · **🔄 Workflow**

</div>

> [!NOTE]
> This is the **planned** workflow. Gate statuses below are all "planned"; update them as work progresses. The start date is set when the team confirms the milestone deadline, so the plan is written in days.

---

## 👥 Five Workstreams

Three backend (W1–W3), two frontend (W4–W5). Each member owns one workstream end to end and reviews one neighbouring workstream's pull requests.

| | Workstream | Track | Owner | Deliverables |
|---|---|---|---|---|
| 🧠 | **W1** ML Core | Backend | Member 1: `<name>` | Exported ONNX model, evaluation report, model card |
| ⚙️ | **W2** API and Data Platform | Backend | Member 2: `<name>` | Running API, schema, advice dataset, OpenAPI file |
| 🏘️ | **W3** Outbreak, Risk and Alerts | Backend | Member 3: `<name>` | Cluster and risk services, simulator, threshold references |
| 📱 | **W4** Farmer PWA | Frontend | Member 4: `<name>` | Installable PWA, offline shell, translations |
| 🗺️ | **W5** Map, Alerts and Officer Dashboard | Frontend | Member 5: `<name>` | Map and alerts views, officer dashboard, mock server |

<details>
<summary><b>Detailed responsibilities</b></summary>

| Workstream | Responsibilities |
|---|---|
| **W1** | Prepare PlantVillage and PlantDoc data; train MobileNetV3 with field-style augmentation; calibrate confidence; build Grad-CAM and severity estimate; export to ONNX; run the evaluation |
| **W2** | Build FastAPI and `/diagnose`; design database and grid-cell privacy rules; load W1's model; curate Tamil and English advice; Web Push subscription; anonymous device registration and officer login; deployment and CI; publish the OpenAPI contract |
| **W3** | Generate simulated detections; DBSCAN clustering and cluster lifecycle; officer verify endpoints; Open-Meteo risk engine with cited thresholds; alert dispatch; on-demand clustering for demos |
| **W4** | App shell, manifest, service worker; camera capture and upload; result screen (confidence, heatmap, severity, advice); Tamil and English text and speech; consent screen with village picker; install prompt; Lighthouse tuning |
| **W5** | Shared design system; Leaflet outbreak map; alerts feed and risk card; push-notification experience; officer review dashboard; demo role and village switcher; mock API server for early work |

</details>

---

## 🔗 Workstream Interactions

```mermaid
flowchart LR
    W1["🧠 W1<br/>ML Core"] -- "first ONNX model<br/>end of day 3" --> W2["⚙️ W2<br/>API and Data Platform"]
    W2 -- "frozen OpenAPI + mock server<br/>end of day 1" --> W4["📱 W4<br/>Farmer PWA"]
    W2 -- "frozen OpenAPI + mock server<br/>end of day 1" --> W5["🗺️ W5<br/>Map, Alerts, Officer UI"]
    W2 -- "deployed API, HTTPS, CORS<br/>start of day 4" --> W4
    W3["🏘️ W3<br/>Outbreak, Risk, Alerts"] -- "cluster + risk endpoints,<br/>simulated data<br/>midday day 4" --> W5
    W3 -. "shares database with" .- W2
    W4 -- "integrated build<br/>start of day 6" --> ALL(["🔬 End-to-end testing<br/>all members"])
    W5 -- "integrated build<br/>start of day 6" --> ALL
```

### Hand-off schedule

| From | To | What | Due |
|---|---|---|---|
| W2 | W4, W5 | Frozen OpenAPI contract and a mock server | End of day 1 |
| W1 | W2 | First ONNX model with the agreed input and output format | End of day 3 |
| W3 | W5 | Cluster and risk endpoints, plus simulated data in the database | Midday on day 4 |
| W2 | W4 | Deployed API with HTTPS and CORS | Start of day 4 |
| W4, W5 | All | Integrated build for end-to-end testing | Start of day 6 |

---

## 🚦 Gates and Timeline

Backend and frontend run in parallel and meet at an integrated build.

```mermaid
flowchart LR
    D1(["Day 1"]) --> G1{{"G1<br/>OpenAPI frozen"}}
    G1 --> D3(["Day 3"]) --> G2{{"G2<br/>First model in API"}}
    G2 --> D5(["Day 5"]) --> G3{{"G3<br/>Integrated build"}}
    G3 --> D7(["Day 7"]) --> G4{{"G4<br/>Final demo"}}
```

| Gate | When | Passes when | Status |
|---|---|---|---|
| **G1** OpenAPI frozen | End of day 1 | Contract published, mock server runs, database schema migrated | ⬜ Planned |
| **G2** First model in API | End of day 3 | `/diagnose` returns real ONNX predictions; baseline lab and field accuracy recorded | ⬜ Planned |
| **G3** Integrated build | End of day 5 | PWA, map and officer dashboard run against the deployed API with live test-user detections | ⬜ Planned |
| **G4** Final demo | End of day 7 | End-to-end scenario passes; evaluation report, documentation and pitch video done | ⬜ Planned |

> With seven days, stretch goals (on-device model, Hindi and Telugu) are dropped unless a gate finishes early. W1 fine-tunes pre-trained weights rather than training from scratch.

---

## 🤝 Team Practices

- ⏱️ **15-minute stand-up** every working day, plus a short demo of what runs at each gate.
- 🔍 **One pull-request reviewer** from a neighbouring workstream: W1 ↔ W2, W3 ↔ W2, W4 ↔ W5.
- 📝 **Report writing:** each member writes the section for their own workstream.
- 🎬 **Final demo and pitch video** prepared jointly on days 6 and 7.

---

## 🧭 Runtime Workflow: Photo to Alert

```mermaid
flowchart TB
    S1["1 · Capture<br/>PWA camera, on-device resize, optional coarse grid cell (W4)"]
    S2["2 · Diagnose<br/>MobileNetV3, confidence check, Grad-CAM, severity, advice (W1, W2)"]
    S3["3 · Store<br/>detection with random device ID, no PII (W2)"]
    S4["4 · Cluster<br/>DBSCAN per disease over space and time (W3)"]
    S5["5 · Verify and alert<br/>officer decision, then Web Push (W3, W5)"]
    S6["6 · Risk<br/>rule engine: Low, Medium, High (W3)"]
    S1 --> S2 --> S3 --> S4 --> S5
    S5 --> S6
    S2 -. "low confidence" .-> S1
```

---

## 🎬 Demo Plan

A **live end-to-end run with test users, not a field validation.** Four sessions run side by side: Farmer A and Farmer B in two nearby villages, Farmer C in a far village, and the officer.

### Setup checklist

- [ ] Three villages with distances checked in PostGIS: A and B ≈ 2 km apart, C ≥ 20 km away (outside the 5 km radius)
- [ ] Three Chrome profiles for farmers (push does not work in incognito or guest mode); Edge, Firefox or a phone for the officer
- [ ] Each farmer picks a village in the app; all three subscribe to push
- [ ] Demo cluster rule of **2 distinct farmers**, stated aloud
- [ ] Two leaf photos pre-tested to classify as the same disease above the confidence threshold
- [ ] Notification permission granted, OS focus mode off
- [ ] API warmed a few minutes earlier, or run on localhost

### Script

```mermaid
flowchart LR
    A["1 · Farmer A photographs a leaf<br/>diagnosis, severity, advice"] --> B["2 · Farmer B submits<br/>same disease, nearby village"]
    B --> C["3 · Clustering runs<br/>cluster appears in officer queue"]
    C --> D["4 · Officer confirms"]
    D --> E["5 · A and B receive push alert"]
    E --> F["6 · Farmer C (far village)<br/>receives nothing"]
    F --> G["7 · Risk card shows<br/>preventive level"]
```

**Fallback:** the in-app alert feed if push fails.

### Demo risks

| Risk | Mitigation |
|---|---|
| Real photos misclassified by a model trained mostly on lab images | Pre-test photos; retake prompt on low confidence |
| Free hosting sleeps when idle | Warm the API or run on localhost |
| Push needs browser permission | Grant beforehand; in-app feed as fallback |

---

## ⚠️ Project Risks

| Risk | Likelihood / impact | Mitigation | Owner |
|---|---|---|---|
| Accuracy drops from lab to field photos | High / High | Field-style augmentation, PlantDoc validation, report both, retake on low confidence | W1 |
| No real users feed outbreak alerts | High / Medium | Live demo with test users; label simulated data; real data can plug in later | W3 |
| False alarms erode trust | Medium / High | Officer verification; track dismissal rate | W3, W5 |
| Weather rules oversimplify risk | Medium / Medium | Show reasons; cite agronomy sources | W3 |
| Unsuitable advice in Tamil or other languages | Medium / High | Review with an extension source; "confirm with your local officer" note | W2 |
| Model too large or slow for phones | Medium / Medium | MobileNetV3, quantisation, server inference by default | W1, W4 |
| Integration slips on day 5 | Medium / High | Frozen contract and mock server on day 1; demo at each gate | W2, W5 |

---

<div align="center">

[← 🏗️ System Architecture](system-architecture.md) · [🏠 Back to README](README.md)

</div>
