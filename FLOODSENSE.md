# FloodSense MY

**Flood Risk Prediction & Weather Intelligence Dashboard for Malaysia**

---

## Project Overview

FloodSense MY is a web-based tool that helps users monitor weather conditions and estimate **flood risk** for locations in the Klang Valley, Malaysia (Kajang, Klang, Kuala Lumpur, Subang Jaya, etc.).

It combines real-time weather forecast data from Open-Meteo with a custom flood risk prediction model to deliver actionable insights.

**Stack (current):** FastAPI + Jinja templates · Plotly · Leaflet · Tailwind (CDN) · Bootstrap Icons · scikit-learn model

---

## Core Features

### 1. Prediction Modes

| Mode | Description | Status |
|------|-------------|--------|
| **Beginner** | Select location + date → fetch Open-Meteo forecast → run flood model → show risk % | ✅ Implemented |
| **Intermediate** | Manual weather inputs via sliders + number fields → run flood model | ✅ Implemented |

**Intermediate parameters:**
- Precipitation (mm)
- Temperature (°C)
- Humidity (%)
- Wind Speed (km/h)
- Surface Pressure (hPa)
- Cloud Cover (%)
- Precipitation Sum (3h / 6h / 24h)

### 2. Key Functionalities

| Feature | Status |
|---------|--------|
| Location selector (Klang Valley sites) | ✅ |
| Forecast date picker (visible calendar icon, dark theme) | ✅ |
| Open-Meteo live forecast fetch | ✅ |
| Flood risk % + Low / Moderate / High | ✅ |
| Progress bar + gauge visual | ✅ |
| Recommendation + key contributing factors | ✅ |
| Supporting weather block under risk hero | ✅ |
| Clean dark theme dashboard | ✅ (polish ongoing) |
| Live JPS / data.gov.my dashboard widgets | ✅ (home/dashboard) |

---

## Current Focus & Priorities

| Priority | Item | Status |
|---------|------|--------|
| High | Display clear **Flood Risk Percentage** with visual indicator and risk level (Low / Moderate / High) | ✅ Done |
| High | Improve UI/UX consistency across all pages (layout, buttons, cards, tabs) | 🔄 Ongoing |
| Medium | Fix and polish input forms in Intermediate mode | ✅ Done (2-col grid, aligned sliders) |
| Medium | Make action buttons clear and non-confusing | 🔄 Ongoing |
| Low | Optional user login (saved locations & history) | 📋 Planned |
| Low | Freemium model (Free + Premium features) | 📋 Planned |

### Recently completed (UI / predict flow)

- Custom date picker icon (no faint native glyph; box height preserved)
- Tab bullets removed; active tab = cyan underline + fill
- Intermediate form: 2-column param cards, side-by-side slider + value, even 3-col precip sums, no number spinners
- Beginner runs `/api/predict-beginner` (weather + model), not weather-only
- Results hero: large risk %, badge, bar, gauge, recommendation, factors

---

## Suggested next work

1. **Buttons & copy** — unify primary CTAs (“Estimate Flood Risk” / “Run Flood Prediction”), loading states, empty states on Dashboard / Explorer / About.
2. **Cross-page UI kit** — shared card, button, and empty-state patterns on home + explorer.
3. **Model readiness UX** — clear banner when model is missing (script 04 not run).
4. **(Later)** Auth + saved locations; freemium gating.

---

## Quick run (app)

```bash
cd flood_100k_builder_pack
source .venv/bin/activate   # or your venv
# optional: train model first
# python scripts/04_train_random_forest.py ...
uvicorn main:app --reload
```

Open `/predict` for the Flood Risk Estimator.

Dataset / training pipeline notes remain in `README.md`.
