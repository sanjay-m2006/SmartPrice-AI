#!/usr/bin/env python3
"""SmartPrice AI — Backend configuration (env-driven, no secrets in code)."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

# --- CORS: comma-separated list of allowed frontend origins -------------------
CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")

# --- ML artifacts -------------------------------------------------------------
ML_DIR = os.path.join(PROJECT_ROOT, "ml", "models")
MODEL_PATH = os.path.join(ML_DIR, "best_model.joblib")
METADATA_PATH = os.path.join(ML_DIR, "model_metadata.json")
METRICS_PATH = os.path.join(ML_DIR, "metrics.json")
EDA_STATS_PATH = os.path.join(ML_DIR, "eda_stats.json")
SHAP_GLOBAL_PATH = os.path.join(ML_DIR, "shap_global.json")
DATASET_CSV = os.path.join(PROJECT_ROOT, "ml", "dataset", "smartphones_india.csv")

# --- Price category bands (project-defined; keep in sync with ml/train.py) ----
PRICE_BANDS = [
    {"class_id": 0, "label": "Below ₹10,000",   "lo": 0,     "hi": 9999},
    {"class_id": 1, "label": "₹10,000–₹19,999", "lo": 10000, "hi": 19999},
    {"class_id": 2, "label": "₹20,000–₹34,999", "lo": 20000, "hi": 34999},
    {"class_id": 3, "label": "₹35,000–₹49,999", "lo": 35000, "hi": 49999},
    {"class_id": 4, "label": "₹50,000–₹79,999", "lo": 50000, "hi": 79999},
    {"class_id": 5, "label": "₹80,000 and above", "lo": 80000, "hi": None},
]

# --- Recommendation weights (configurable; must sum to 1.0) -------------------
RECOMMENDATION_WEIGHTS = {
    "price":       float(os.environ.get("W_PRICE", 0.25)),
    "processor":   float(os.environ.get("W_PROCESSOR", 0.20)),
    "ram_storage": float(os.environ.get("W_RAM_STORAGE", 0.15)),
    "battery":     float(os.environ.get("W_BATTERY", 0.10)),
    "display":     float(os.environ.get("W_DISPLAY", 0.10)),
    "camera":      float(os.environ.get("W_CAMERA", 0.10)),
    "charging":    float(os.environ.get("W_CHARGING", 0.05)),
    "connectivity": float(os.environ.get("W_CONNECTIVITY", 0.05)),
}

# --- External providers (keys ONLY from environment; never in code) -----------
APISH_BASE_URL = os.environ.get("APISH_BASE_URL", "https://api.api.sh")
APISH_API_KEY = os.environ.get("APISH_API_KEY", "")  # x-api-key header
GSMArena_SEARCH = "/gsmarena/v1/search"
GSMArena_LATEST = "/gsmarena/v1/latest"
GSMArena_PHONE = "/gsmarena/v1/phone"
RELIANCE_SEARCH = "/reliancedigital/v1/search"
RELIANCE_PRODUCT = "/reliancedigital/v1/product"

MOBILEAPI_BASE_URL = os.environ.get("MOBILEAPI_BASE_URL", "https://mobileapi.dev")
MOBILEAPI_API_KEY = os.environ.get("MOBILEAPI_API_KEY", "")

HTTP_TIMEOUT = int(os.environ.get("HTTP_TIMEOUT", 15))
HTTP_MAX_RETRIES = int(os.environ.get("HTTP_MAX_RETRIES", 3))

# --- Synchronization (APScheduler) --------------------------------------------
SYNC_INTERVAL_HOURS = int(os.environ.get("SYNC_INTERVAL_HOURS", 12))   # price checks
SYNC_DAILY_HOUR = int(os.environ.get("SYNC_DAILY_HOUR", 3))            # catalogue refresh
SYNC_TRACK_LIMIT = int(os.environ.get("SYNC_TRACK_LIMIT", 25))         # rotate tracked phones
