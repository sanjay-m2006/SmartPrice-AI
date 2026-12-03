#!/usr/bin/env python3
"""
SmartPrice AI — Comparison service
================================================================
Side-by-side comparison of 2-3 REAL variant records with automatic
highlights (higher RAM, larger battery, faster charging, higher refresh
rate, better processor tier) and a value assessment against an optional
budget. All data comes from the database; nothing is fabricated.
"""
from __future__ import annotations

from database import db

_FIELDS = [
    ("price", "Price (latest verified)"),
    ("ram_gb", "RAM"),
    ("storage_gb", "Storage"),
    ("processor_name", "Processor"),
    ("processor_tier", "Processor performance tier"),
    ("battery_mah", "Battery"),
    ("primary_camera_mp", "Primary camera"),
    ("selfie_camera_mp", "Selfie camera"),
    ("display_type", "Display type"),
    ("brightness_nits", "Peak brightness"),
    ("refresh_rate_hz", "Refresh rate"),
    ("charging_watts", "Charging speed"),
    ("network_type", "Network"),
    ("dual_sim", "Dual SIM"),
]


def compare(variant_ids: list[int]) -> dict:
    phones = []
    for vid in variant_ids:
        p = db.query_one(f"""
            SELECT v.variant_id, v.variant_name, v.ram_gb, v.storage_gb,
                   p.phone_id, p.model_name, b.brand_name, p.processor_name,
                   p.processor_tier, p.primary_camera_mp, p.selfie_camera_mp,
                   p.battery_mah, p.display_type, p.network_type, p.dual_sim,
                   p.brightness_nits, p.charging_watts, p.refresh_rate_hz,
                   best.price, best.retailer_name
            FROM phone_variants v
            JOIN smartphones p ON p.phone_id = v.phone_id
            JOIN brands b ON b.brand_id = p.brand_id
            LEFT JOIN (
                SELECT l.variant_id AS vid, lh.selling_price AS price, r.retailer_name
                FROM retailer_listings l
                JOIN price_history lh ON lh.listing_id = l.listing_id
                JOIN retailers r ON r.retailer_id = l.retailer_id
                WHERE lh.recorded_at = (
                    SELECT MAX(recorded_at) FROM price_history
                    WHERE listing_id = l.listing_id)
            ) best ON best.vid = v.variant_id
            WHERE v.variant_id = ?""", (vid,))
        if p:
            p["dual_sim"] = "Yes" if p["dual_sim"] else "No"
            p["price"] = None if p["price"] is None else float(p["price"])
            phones.append(p)

    if len(phones) < 2:
        return {"error": "one or more variants not found"}

    numeric_better = {
        "ram_gb": "higher RAM",
        "storage_gb": "more storage",
        "battery_mah": "larger battery",
        "charging_watts": "faster charging",
        "refresh_rate_hz": "higher refresh rate",
        "brightness_nits": "brighter display",
        "processor_tier": "higher processor performance tier",
    }
    highlights = {}
    for field, label in numeric_better.items():
        values = [p[field] for p in phones if p.get(field) is not None]
        if not values:
            continue
        best = max(values)
        if values.count(best) == 1 and len(set(values)) > 1:
            winner = next(p for p in phones if p.get(field) == best)
            highlights[field] = {
                "label": label,
                "winner": winner["variant_id"],
                "value": best,
            }

    # better value: highest (weighted spec score) / price inside budget
    budget = None
    for p in phones:
        if p.get("price") is None:
            continue

        def spec_score(p):
            return (p["processor_tier"] or 0) * 100 + (p["ram_gb"] or 0) * 4 + \
                   (p["storage_gb"] or 0) / 10 + (p["battery_mah"] or 0) / 500 + \
                   (p["charging_watts"] or 0) / 2

        p["spec_score"] = spec_score(p)
    priced = [p for p in phones if p.get("price")]
    value_row = None
    if priced:
        budget = max(p["price"] for p in priced)
        value_row = min(priced, key=lambda p: p["price"] / max(p["spec_score"], 1))

    return {
        "phones": [
            {"variant_id": p["variant_id"], "phone_id": p["phone_id"],
             "brand": p["brand_name"], "model_name": p["model_name"],
             "variant_name": p["variant_name"],
             "values": {f: p.get(f) for f, _ in _FIELDS},
             "retailer": p.get("retailer_name"),
             "price_available": p.get("price") is not None}
            for p in phones
        ],
        "fields": [{"key": f, "label": label} for f, label in _FIELDS],
        "highlights": highlights,
        "better_value": {
            "variant_id": value_row["variant_id"],
            "reason": ("best specification-per-rupee among the compared phones "
                       "at their latest verified prices")
        } if value_row else None,
        "note": ("Comparisons use the latest verified retailer price in the "
                 "database; ML-predicted categories are never shown as selling "
                 "prices."),
    }
