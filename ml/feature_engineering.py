#!/usr/bin/env python3
"""
SmartPrice AI — Feature engineering
================================================================
Shared transforms used by BOTH the ML training pipeline and the Flask
prediction service, so training and serving always see identical features.

Design decisions (documented per project spec §11):
  * Brand / phone model names are NOT used as predictors — they would let the
    model memorise products instead of learning spec→price relationships, and
    they do not generalise to unseen phones. The original processor name and
    brand are retained in the catalogue for display only.
  * `processor_name` is normalised into two features:
      - chipset_maker  : nominal category (Qualcomm / MediaTek / Samsung /
                         Apple / Google / Unisoc) — one-hot encoded.
      - processor_tier : documented 1..8 ordinal performance band derived
        from approximate AnTuTu v10 public benchmark aggregates (see
        ml/dataset/build_dataset.py header for the full mapping table).
  * dual_sim is binary-encoded (Yes=1 / No=0).
  * network_type is kept as the highest supported generation (3G/4G/5G),
    one-hot encoded.
"""
from __future__ import annotations

import re

# --- Canonical feature schema (order matters; validated at prediction time) ---
NUMERIC_FEATURES = [
    "ram_gb",
    "storage_gb",
    "battery_mah",
    "primary_camera_mp",
    "selfie_camera_mp",
    "processor_tier",
    "brightness_nits",
    "charging_watts",
    "refresh_rate_hz",
]

CATEGORICAL_FEATURES = [
    "display_type",
    "network_type",
    "dual_sim",
    "chipset_maker",
]

FEATURE_ORDER = NUMERIC_FEATURES + CATEGORICAL_FEATURES

CHIPSET_MAKERS = ["Qualcomm", "MediaTek", "Samsung", "Apple", "Google", "Unisoc"]

# Normalisation rules: substring (lower-cased) -> canonical maker
_MAKER_RULES = [
    (r"snapdragon|qualcomm|sd\d", "Qualcomm"),
    (r"dimensity|helio|mediatek", "MediaTek"),
    (r"exynos", "Samsung"),
    (r"apple|a1[3-9]\s*bionic|bionic", "Apple"),
    (r"tensor", "Google"),
    (r"unisoc|tiger", "Unisoc"),
]

# Allowed canonical values for categorical inputs (input validation)
ALLOWED_DISPLAY_TYPES = ["AMOLED", "OLED", "IPS LCD"]
ALLOWED_NETWORK_TYPES = ["3G", "4G", "5G"]


def normalize_processor_name(raw: str | None) -> str | None:
    """Trim and lightly normalise a chipset name (keeps the human-readable name)."""
    if raw is None:
        return None
    return re.sub(r"\s+", " ", str(raw)).strip()


def chipset_maker(processor_name: str | None) -> str | None:
    """Derive the chipset manufacturer from a processor name."""
    if not processor_name:
        return None
    low = processor_name.lower()
    for pattern, maker in _MAKER_RULES:
        if re.search(pattern, low):
            return maker
    return None


def derive_features(record: dict) -> dict:
    """
    Build the model feature vector (dict in FEATURE_ORDER) from a raw
    specification record (e.g. user prediction input or catalogue row).
    Missing optional values are passed through as None and handled by the
    SimpleImputer inside the preprocessing pipeline.
    """
    proc = normalize_processor_name(record.get("processor_name")) or record.get(
        "processor_tier_hint", None
    )
    dual = record.get("dual_sim")
    dual_bin = None if dual is None else (1 if str(dual).lower() in ("1", "yes", "true") else 0)

    features = {
        "ram_gb": record.get("ram_gb"),
        "storage_gb": record.get("storage_gb"),
        "battery_mah": record.get("battery_mah"),
        "primary_camera_mp": record.get("primary_camera_mp"),
        "selfie_camera_mp": record.get("selfie_camera_mp"),
        "processor_tier": record.get("processor_tier"),
        "brightness_nits": record.get("brightness_nits"),
        "charging_watts": record.get("charging_watts"),
        "refresh_rate_hz": record.get("refresh_rate_hz"),
        "display_type": record.get("display_type"),
        "network_type": record.get("network_type"),
        "dual_sim": dual_bin,
        "chipset_maker": chipset_maker(proc),
    }
    return features


def validate_input(record: dict, required: list[str] | None = None) -> list[str]:
    """
    Validate a user prediction input. Returns a list of human-readable error
    messages (empty list == valid). Ranges follow real-world specification
    limits rather than arbitrary bounds.
    """
    errors: list[str] = []
    numeric_ranges = {
        "ram_gb": (1, 32),
        "storage_gb": (8, 2048),
        "battery_mah": (1000, 20000),
        "primary_camera_mp": (0.3, 200),
        "selfie_camera_mp": (0.3, 100),
        "processor_tier": (1, 8),
        "brightness_nits": (200, 10000),
        "charging_watts": (5, 320),
        "refresh_rate_hz": (30, 240),
    }
    required = required or ["ram_gb", "storage_gb", "battery_mah", "processor_tier"]

    for field in required:
        if record.get(field) in (None, ""):
            errors.append(f"'{field}' is required.")

    for field, (lo, hi) in numeric_ranges.items():
        val = record.get(field)
        if val in (None, ""):
            continue
        try:
            val = float(val)
        except (TypeError, ValueError):
            errors.append(f"'{field}' must be a number.")
            continue
        if val < 0 or val < lo:
            errors.append(f"'{field}' must be at least {lo}.")
        elif val > hi:
            errors.append(f"'{field}' must be at most {hi}.")

    if record.get("display_type") not in (None, "") and record["display_type"] not in ALLOWED_DISPLAY_TYPES:
        errors.append(f"'display_type' must be one of {ALLOWED_DISPLAY_TYPES}.")
    if record.get("network_type") not in (None, "") and record["network_type"] not in ALLOWED_NETWORK_TYPES:
        errors.append(f"'network_type' must be one of {ALLOWED_NETWORK_TYPES}.")

    return errors
