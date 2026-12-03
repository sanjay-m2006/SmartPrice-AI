#!/usr/bin/env python3
"""
SmartPrice AI — Preprocessing pipeline
================================================================
Builds the sklearn ColumnTransformer used identically for training and
inference:

  numeric  -> SimpleImputer(median) -> StandardScaler
  nominal  -> SimpleImputer(most_frequent) -> OneHotEncoder(handle_unknown)

processor_tier is an ordinal performance band, so it is scaled with the other
numeric features. dual_sim is binary-encoded upstream (feature_engineering).
"""
from __future__ import annotations

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

try:  # package import (from Flask backend) vs script import (from ml/)
    from .feature_engineering import NUMERIC_FEATURES, CATEGORICAL_FEATURES
except ImportError:  # pragma: no cover
    from feature_engineering import NUMERIC_FEATURES, CATEGORICAL_FEATURES


def build_preprocessor() -> ColumnTransformer:
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipeline, NUMERIC_FEATURES),
            ("cat", categorical_pipeline, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
        verbose_feature_names_out=True,
    )


def transformed_feature_names(preprocessor: ColumnTransformer) -> list[str]:
    """Output feature names after fitting (e.g. 'num__ram_gb', 'cat__display_type_AMOLED')."""
    return list(preprocessor.get_feature_names_out())


def readable_name(transformed: str) -> str:
    """Map a transformed column name back to a human-readable feature label."""
    name = transformed.split("__", 1)[-1]
    pretty = {
        "ram_gb": "RAM",
        "storage_gb": "Internal storage",
        "battery_mah": "Battery capacity",
        "primary_camera_mp": "Primary camera",
        "selfie_camera_mp": "Selfie camera",
        "processor_tier": "Processor performance tier",
        "brightness_nits": "Peak brightness",
        "charging_watts": "Charging speed",
        "refresh_rate_hz": "Refresh rate",
        "dual_sim": "Dual SIM",
    }
    if name in pretty:
        return pretty[name]
    for key, label in [
        ("display_type_", "Display type"),
        ("network_type_", "Network"),
        ("chipset_maker_", "Chipset maker"),
        ("dual_sim_", "Dual SIM"),
    ]:
        if name.startswith(key):
            suffix = name[len(key):].replace("_", " ").strip()
            if key == "dual_sim_":
                suffix = "Yes" if suffix in ("1", "yes", "true") else "No"
            return f"{label}: {suffix}"
    return name
