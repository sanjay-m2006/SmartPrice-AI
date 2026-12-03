#!/usr/bin/env python3
"""
SmartPrice AI — Price tracking service
================================================================
Retailer listings and price history for a variant, plus multi-retailer
comparison. A price is reported as 'live' only when its last check is recent
(within STALE_HOURS); otherwise the response marks it stale.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from database import db

STALE_HOURS = 48  # a price older than this is flagged stale, never shown as live


def variant_prices(variant_id: int) -> dict | None:
    variant = db.query_one(
        """SELECT v.variant_id, v.variant_name, v.ram_gb, v.storage_gb,
                  p.phone_id, p.model_name, b.brand_name
           FROM phone_variants v
           JOIN smartphones p ON p.phone_id = v.phone_id
           JOIN brands b ON b.brand_id = p.brand_id
           WHERE v.variant_id = ?""", (variant_id,))
    if not variant:
        return None
    variant["listings"] = []
    for l in db.query_all(
            """SELECT l.listing_id, l.product_url, l.availability, l.last_checked,
                      r.retailer_id, r.retailer_name, r.website,
                      lh.selling_price, lh.mrp, lh.offer_description, lh.recorded_at
               FROM retailer_listings l
               JOIN retailers r ON r.retailer_id = l.retailer_id
               LEFT JOIN (
                   SELECT * FROM price_history ph
                   WHERE ph.recorded_at = (
                       SELECT MAX(recorded_at) FROM price_history
                       WHERE listing_id = ph.listing_id)
               ) lh ON lh.listing_id = l.listing_id
               WHERE l.variant_id = ?""", (variant_id,)):
        last = l.get("recorded_at")
        checked = l.get("last_checked")
        stamp = last or checked
        live = False
        if stamp:
            try:
                stamp_dt = datetime.strptime(str(stamp)[:19], "%Y-%m-%d %H:%M:%S")
                live = datetime.utcnow() - stamp_dt <= timedelta(hours=STALE_HOURS)
            except ValueError:
                live = False
        variant["listings"].append({
            "listing_id": l["listing_id"],
            "retailer": l["retailer_name"],
            "website": l["website"],
            "price": None if l["selling_price"] is None else float(l["selling_price"]),
            "mrp": None if l["mrp"] is None else float(l["mrp"]),
            "offer_description": l["offer_description"],
            "price_available": l["selling_price"] is not None,
            "availability": l["availability"],
            "product_url": l["product_url"],
            "recorded_at": l["recorded_at"],
            "is_live": live,
        })
    prices = [l["price"] for l in variant["listings"] if l["price"] is not None]
    variant["summary"] = {
        "lowest_price": min(prices) if prices else None,
        "highest_price": max(prices) if prices else None,
        "retailer_count": len(variant["listings"]),
        "all_prices_live": bool(variant["listings"]) and
                           all(l["is_live"] for l in variant["listings"]),
    }
    return variant


def price_history(variant_id: int) -> dict | None:
    variant = db.query_one(
        "SELECT variant_id, variant_name FROM phone_variants WHERE variant_id = ?",
        (variant_id,))
    if not variant:
        return None
    rows = db.query_all(
        """SELECT lh.selling_price, lh.mrp, lh.recorded_at, r.retailer_name
           FROM price_history lh
           JOIN retailer_listings l ON l.listing_id = lh.listing_id
           JOIN retailers r ON r.retailer_id = l.retailer_id
           WHERE l.variant_id = ?
           ORDER BY lh.recorded_at ASC""", (variant_id,))
    prices = [float(r["selling_price"]) for r in rows]
    variant["history"] = [
        {"price": float(r["selling_price"]),
         "mrp": None if r["mrp"] is None else float(r["mrp"]),
         "retailer": r["retailer_name"], "recorded_at": r["recorded_at"]}
        for r in rows]
    variant["stats"] = {
        "current_price": prices[-1] if prices else None,
        "lowest_recorded": min(prices) if prices else None,
        "highest_recorded": max(prices) if prices else None,
        "previous_price": prices[-2] if len(prices) > 1 else None,
        "observations": len(rows),
    }
    return variant
