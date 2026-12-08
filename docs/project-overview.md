<div align="center">

<img src="../assets/banner.svg" alt="KrishiNetra" width="100%"/>

# 🌿 Project Overview

*Why KrishiNetra exists, what it does, and how the work is scoped.*

![Status](https://img.shields.io/badge/status-proposed%20%2F%20in%20planning-f59e0b?style=flat-square)
![Scope](https://img.shields.io/badge/plan-5%20workstreams%20%C2%B7%204%20gates%20%C2%B7%207%20days-059669?style=flat-square)

[🏠 README](README.md) · **📘 Overview** · [🏗️ Architecture](system-architecture.md) · [🔄 Workflow](project-workflow.md)

</div>

> [!IMPORTANT]
> KrishiNetra is a **proposed** project. Everything here describes the planned design from the project documentation. No accuracy figures, user numbers or deployment URLs exist yet, and all metrics mentioned are **targets**.

---

## 📌 At a Glance

| | |
|---|---|
| **Name** | KrishiNetra |
| **Tagline** | From a leaf diagnosis to an early community warning. |
| **What it is** | An installable, offline-capable web app (PWA) in Tamil and English, backed by a FastAPI service and a lightweight CNN |
| **Users** | 🧑‍🌾 Smallholder farmers · 🧑‍💼 Agricultural extension officers |
| **Core idea** | Detection is saturated, so we wrap it with community alerts, weather-based early risk and officer verification |
| **Team and plan** | Five members (3 backend, 2 frontend), five workstreams, one week |

---

## 🚨 The Problem

Plant pests and diseases destroy **up to 40%** of global crop production every year, costing the global economy **over USD 220 billion** ([FAO](https://www.fao.org/plant-production-protection/about/)).

| | Barrier | Why it hurts |
|---|---|---|
| ⏳ | **Late detection** | Symptoms are noticed only after the disease has spread across a field |
| 🎲 | **Guesswork** | Unsure farmers often spray whatever is available ([Harvard D3](https://d3.harvard.edu/platform-digit/submission/plantix-bringing-crop-science-machine-learning-to-millions/index.html)) |
| 🏝️ | **Isolation** | An outbreak building two villages away is invisible; warnings travel by word of mouth |
| 🔌 | **Access barriers** | Advice in an unfamiliar language, or an app needing steady connectivity, goes unused. *A design assumption we plan to validate with users.* |

---

## 🔎 What Already Exists

Image diagnosis and crowd-sourced alerts both exist, so detection plus alerts alone is not new.

| Solution | What it does | Community alerts | Offline / language |
|---|---|---|---|
| [Plantix](https://www.gsma.com/solutions-and-impact/connectivity-for-good/mobile-for-development/programme/agritech/detecting-and-managing-crop-pests-and-diseases-with-ai-insights-from-plantix/) | Photo diagnosis, ~800 symptoms, 60 crop types | District-level outbreak tracking and automated alerts | 20 languages; offline not stated |
| [xarvio Scouting](https://xarvio-itl02.basf.com/ca/en/products/scouting/disease-identification.html) | 1,100+ diseases, 50+ crops | Community radar with nearby alerts | Not stated |
| [Cassava surveillance, Uganda](https://arxiv.org/abs/1908.04237) | Research system for viral diseases and pests | Farmer reports feed a 76-week national pilot | Not stated |

> [!NOTE]
> "Not stated" means the page we reviewed does not mention it, not that the feature is absent. We will confirm these gaps by testing the apps before claiming them in the final report.

---

## 🎯 Five Gaps We Target

| # | Gap | Our response | Closed by |
|:-:|---|---|---|
| 1 | Village-level alerts that reach *farmers* | Village-grid alerts delivered to farmers | Community alerts |
| 2 | Farmer-facing, weather-linked preventive risk | Per-crop risk from forecast + nearby confirmed cases | Weather early risk |
| 3 | Expert review before an alert is sent | Officer review of every cluster; false-alarm rate measured | Officer verification |
| 4 | Offline-first use | PWA with cached app shell (on-device model is a stretch) | Delivery |
| 5 | Published reliability | Accuracy reported separately for lab and field images; calibrated confidence | Detection core |

---

## 🧩 The Five Layers

```mermaid
flowchart TB
    L1["🍃 Detection core<br/>disease, calibrated confidence, Grad-CAM, severity"]
    L2["🏘️ Community alerts<br/>consented, coarse-location clustering"]
    L3["🌦️ Weather early risk<br/>crop + forecast + nearby verified cases"]
    L4["🧑‍💼 Officer verification<br/>confirm or dismiss before wide alert"]
    L5["📲 Delivery<br/>installable PWA, offline shell, Tamil and English"]
    L1 --> L2 --> L4
    L3 --> L4
    L4 --> L5
    L1 --> L5
```

---

## 👥 What Each User Can Do

<table>
<tr>
<td width="50%" valign="top">

### 🧑‍🌾 Farmer
- Photograph a leaf → disease name, confidence, severity, heatmap
- Hear advice in Tamil or English, or read it
- See nearby confirmed outbreaks on a map
- Get an alert when a cluster forms close by
- See a weather-based crop risk level for coming days
- Keep using the app on weak connections (cached shell, retake prompt instead of a wrong answer)

</td>
<td width="50%" valign="top">

### 🧑‍💼 Extension officer
- Review incoming clusters with photos and heatmaps
- Confirm or dismiss each cluster
- Send the verified alert to the affected area
- Dismissed clusters are archived; labels kept for retraining

</td>
</tr>
</table>

---

## 📦 Scope

| ✅ Core (must deliver) | 🌱 Stretch | 🚫 Out of scope |
|---|---|---|
| Disease classifier · severity · Grad-CAM · PWA · Tamil and English advice · outbreak clustering on live test-user detections (simulated data only for tuning) · rule-based weather risk · officer review screen | On-device inference · retraining from verified labels · a learned risk model · Hindi and Telugu | Pesticide sales · hardware sensors · a native mobile app |

> With seven days, stretch goals are dropped unless a gate finishes early.

---

## 🔐 Privacy and Ethics in Brief

- 📍 Location sharing is **opt-in**, stored only as a **~1 km grid cell**; no names, phone numbers or exact coordinates.
- 🖼️ Photos are stored **only with consent** and can be deleted by the user.
- ⚖️ Results are **advice, not guarantees**; each shows confidence and a prompt to confirm serious cases with a local officer.
- 🧪 Simulated data is **always labelled as simulated**.

---

## 📏 Success Targets

> [!CAUTION]
> These are targets agreed as a team, **not results**.

| Area | Target | Owner |
|---|---|---|
| Model quality | Lab and field accuracy reported separately, gap stated | W1 |
| Reliability | Low-confidence photos rejected instead of misdiagnosed | W1 |
| Outbreak engine | Two nearby test farmers trigger a cluster; officer confirms; both alerted; distant third not | W3 |
| Verification | Every wide alert passes an officer decision | W3, W5 |
| Installability | Installs from browser; shell works offline | W4 |
| Language | Core screens and advice in Tamil and English | W4 |
| End to end | One scenario runs from photo to alert on a phone | All |

---

<div align="center">

**Next:** [🏗️ System Architecture →](system-architecture.md)

</div>
