# SmartPrice AI

**AI-Powered Smartphone Price Prediction, Comparison and Real-Time Recommendation Platform**
(Target market: India · currency: INR ₹)

SmartPrice AI is a full-stack Machine Learning project: a Flask REST API + MySQL database,
a React (Vite + Tailwind + Recharts) dashboard, and a complete scikit-learn pipeline that
predicts a smartphone's **price category** from its essential specifications, explains every
prediction with **SHAP**, and recommends **real** phones from a curated Indian-market
catalogue with tracked prices.

> **Honesty rules enforced everywhere in the app**
> * An ML prediction is a **price category estimate**, never a selling price.
> * Catalogue prices carry their source and observation date; prices are labelled **live**
>   only when the sync service has verified them recently.
> * All metrics shown in ML Insights are **measured** evaluation results — nothing is hardcoded.
> * The only simulated records are price-history points explicitly labelled `[demo]`.

---

## 1. What's in this repository

```
SmartPrice-AI/
├── frontend/          React 18 + Vite + Tailwind + Recharts + Lucide dashboard
│   ├── src/components, pages, layouts, services, hooks, utils
│   └── (npm install && npm run dev  →  http://localhost:5173)
├── backend/           Flask REST API (spec §19 endpoints), services, integrations
│   ├── app.py, config.py, routes/, services/
│   ├── database/      schema.sql (MySQL), db.py (MySQL or SQLite dev fallback), seed.py
│   ├── integrations/  API.SH GSMArena + Reliance Digital clients (verified live)
│   └── .env.example   ← copy to .env, add APISH_API_KEY
├── ml/                The machine learning pipeline
│   ├── dataset/       build_dataset.py + smartphones_india.csv (113 real models / 216 variants)
│   ├── eda.py, preprocessing.py, feature_engineering.py
│   ├── train.py, evaluate.py, explain.py, save_model.py, export_web_model.py
│   ├── models/        best_model.joblib, metrics.json, eda_stats.json, shap_global.json, web_model.json
│   └── eda_output/    EDA + evaluation + SHAP charts (PNG)
├── docs/              architecture.md, er-diagram.png, api_integration_notes.md, project report
└── README.md
```

There is also `SmartPrice-AI-Demo.html` (next to this folder): a single-file, offline
interactive demo that embeds the **real trained model** (exact coefficients) and the **real
catalogue + metrics**, so the whole product can be explored without running anything.

## 2. Quick start

### Prerequisites
Python 3.10+, Node 18+, and either MySQL 8 (production) or nothing extra (dev fallback uses SQLite).

### 2.1 Machine learning pipeline
```bash
cd SmartPrice-AI/ml
pip install -r ../backend/requirements.txt   # shared deps (sklearn, shap, pandas, joblib…)

python3 dataset/build_dataset.py   # builds the curated real dataset → dataset/smartphones_india.csv
python3 eda.py                     # EDA charts → eda_output/
python3 train.py                   # trains KNN / SVM / RF / DT + LR baseline (group-aware split)
python3 evaluate.py                # comparison charts from metrics.json
python3 explain.py                 # SHAP global importance + plots → models/shap_global.json
python3 export_web_model.py        # exports the deployed model for in-browser inference
```

Measured training results on the held-out group split (110 phone models, zero variant
leakage) — these are real, re-run any time:

| Model               | Accuracy | Macro F1 | Train time |
| ------------------- | -------- | -------- | ---------- |
| Logistic Regression | **72.4%**| **66.6%**| 0.2 s      |
| KNN                 | 65.5%    | 61.7%    | 2.1 s      |
| SVM (RBF)           | 65.5%    | 59.5%    | 0.4 s      |
| Random Forest       | 62.1%    | 56.8%    | 9.3 s      |
| Decision Tree       | 56.9%    | 49.3%    | 1.1 s      |

The selection metric is **macro F1** (spec §10). Logistic Regression won on this dataset size
and is the deployed model — served by the API and embedded in the web demo.

### 2.2 Database + backend
```bash
cd SmartPrice-AI/backend
cp .env.example .env          # set DATABASE_URL (MySQL) and APISH_API_KEY when available

# MySQL (production): create schema and user first
mysql -u root -p < database/schema.sql
# dev without MySQL: just run — db.py falls back to SQLite automatically

python3 database/seed.py --reset --demo-history   # ingest catalogue (option: labelled demo history)
python3 app.py                                    # → http://localhost:5000
```

### 2.3 Frontend
```bash
cd SmartPrice-AI/frontend
npm install
npm run dev          # → http://localhost:5173 (proxies /api to :5000)
```

## 3. REST API (all verified working)

| Method | Endpoint | Purpose |
| ------ | -------- | ------- |
| GET  | `/api/health` | service + database status |
| GET  | `/api/dashboard` | stats, latest phones, brands (all from DB) |
| GET  | `/api/phones` | paginated catalogue: search / filters / sort |
| GET  | `/api/phones/latest` | newest records |
| GET  | `/api/phones/search` | quick search |
| GET  | `/api/phones/<id>` | details incl. variants + latest prices |
| GET  | `/api/phones/<id>/variants` | variant list |
| POST | `/api/predict` | ML prediction + probabilities + SHAP (`save: true` persists) |
| GET  | `/api/predictions` | prediction history |
| GET  | `/api/ml/explain/<prediction_id>` | stored-prediction explanation |
| POST | `/api/recommend` | weighted recommendations (configurable) |
| GET  | `/api/recommend/categories` | best-of categories |
| POST | `/api/compare` | 2–3 phone comparison with highlights |
| GET  | `/api/prices/<variant_id>` | multi-retailer prices (live/stale flag) |
| GET  | `/api/prices/history/<variant_id>` | price history + min/max stats |
| GET  | `/api/ml/metrics` | real evaluation metrics + dataset stats |
| GET  | `/api/sync/status` | provider setup state + sync_logs |
| POST | `/api/sync/run` | trigger a sync job manually |
| POST | `/api/assistant` | rule-based mobile assistant |

Example:
```bash
curl -X POST localhost:5000/api/predict -H "Content-Type: application/json" \
  -d '{"ram_gb":16,"storage_gb":512,"battery_mah":6000,"primary_camera_mp":200,
       "selfie_camera_mp":50,"processor_name":"Snapdragon 8 Elite","processor_tier":8,
       "display_type":"AMOLED","network_type":"5G","dual_sim":"Yes",
       "brightness_nits":4500,"charging_watts":120,"refresh_rate_hz":144,"save":true}'
# → {"predicted_category":"₹80,000 and above","probabilities":{...},"top_contributors":[...]}
```

## 4. External data integrations (API.SH)

`backend/integrations/` implements the API.SH clients used for
**GSMArena specifications** (`/gsmarena/v1/search|latest|phone`) and **Reliance Digital
prices** (`/reliancedigital/v1/search|product`) with timeouts, retries + backoff, 429
handling, TTL caching and key handling via the `x-api-key` header from `.env`.

**Live verification (2026-11-21):** without a key the real endpoint answers
`{"success":false,"error":"missing api key: send it in the x-api-key header"}` — the paths
and auth scheme are therefore verified. Until a key is set, every sync job writes
`status=skipped_no_api_key` to `sync_logs` and the app keeps the last valid catalogue —
a clearly marked integration setup state, never a fake success. See
`docs/api_integration_notes.md`.

## 5. Data provenance

* `ml/dataset/build_dataset.py` contains **113 real smartphone models** (216 RAM/storage
  variants, 16 brands) with specifications compiled from public spec sheets and **approximate
  India street prices** observed around the dataset date (2026-11-15). Every row carries
  `source_name=curated_public_listings` and the observation date.
* Price categories are generated **programmatically** from those prices using the six
  project-defined bands.
* Seed retailer "Public Compiled Listings" holds the compiled prices; a "Reliance Digital"
  retailer row exists for the live integration but has **no** invented listings.
* `seed.py --demo-history` optionally adds price observations explicitly labelled
  `[demo] simulated price observation` so charts have data offline. They are always badge-marked in the UI.

## 6. Scheduled synchronisation

APScheduler jobs (configurable in `.env`): price checks every 12 h, catalogue refresh daily
03:00 UTC, spec verification weekly — all rotating a limited tracked set per run to respect
free API quotas. The ML model is **never** auto-retrained on sync.

## 7. Security notes

API keys only in `.env` (never in code or the frontend) · parameterised SQL everywhere ·
CORS restricted to the configured frontend origins · input validation on every predict/recommend
call · no secrets in logs · clear error codes (400/404/422/500).

## 8. Deployment

* **Frontend** — `npm run build` → static bundle on Vercel/Netlify (`VITE_API_BASE` → backend URL).
* **Backend** — Render/Railway/PythonAnywhere: `pip install -r requirements.txt`, set env vars
  (`DATABASE_URL`, `APISH_API_KEY`, `CORS_ORIGINS`), `gunicorn app:app`.
* **Database** — any managed MySQL 8; run `backend/database/schema.sql` once.
