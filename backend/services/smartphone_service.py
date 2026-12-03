#!/usr/bin/env python3
"""
SmartPrice AI — Smartphone catalogue service
================================================================
All catalogue reads: dashboard statistics, listing/search/filter/sort/pagination,
phone details and variants. Every query is parameterised (SQL-injection safe).
"""
from __future__ import annotations

from database import db, engine_description

_SORTS = {
    "price_asc":   "best_price ASC NULLS LAST",
    "price_desc":  "best_price DESC NULLS LAST",
    "latest":      "p.phone_id DESC",
    "ram":         "v.ram_gb DESC",
    "battery":     "p.battery_mah DESC",
}


def dashboard_stats() -> dict:
    phones = db.query_one("SELECT COUNT(*) AS n FROM smartphones")["n"]
    brands = db.query_one("SELECT COUNT(*) AS n FROM brands")["n"]
    listings = db.query_one("SELECT COUNT(*) AS n FROM retailer_listings")["n"]
    variants = db.query_one("SELECT COUNT(*) AS n FROM phone_variants")["n"]
    predictions = db.query_one("SELECT COUNT(*) AS n FROM prediction_history")["n"]
    last_sync = db.query_one(
        "SELECT provider, status, synced_at FROM sync_logs ORDER BY synced_at DESC LIMIT 1")
    return {
        "total_smartphones": phones,
        "total_variants": variants,
        "total_brands": brands,
        "total_listings": listings,
        "predictions_performed": predictions,
        "last_sync": last_sync,
        "database": engine_description(),
    }


def list_phones(filters: dict) -> dict:
    """Filtered / sorted / paginated catalogue with the latest verified price."""
    where, params = ["1=1"], []
    if q := filters.get("q"):
        where.append("(p.model_name LIKE ? OR b.brand_name LIKE ? OR p.processor_name LIKE ?)")
        like = f"%{q}%"
        params += [like, like, like]
    if brand := filters.get("brand"):
        where.append("b.brand_name = ?")
        params.append(brand)
    if bmin := filters.get("min_price"):
        where.append("price.price >= ?")
        params.append(float(bmin))
    if bmax := filters.get("max_price"):
        where.append("(price.price IS NULL OR price.price <= ?)")
        params.append(float(bmax))
    if ram := filters.get("min_ram"):
        where.append("v.ram_gb >= ?")
        params.append(int(ram))
    if storage := filters.get("min_storage"):
        where.append("v.storage_gb >= ?")
        params.append(int(storage))
    if bat := filters.get("min_battery"):
        where.append("p.battery_mah >= ?")
        params.append(int(bat))
    if disp := filters.get("display_type"):
        where.append("p.display_type = ?")
        params.append(disp)
    if net := filters.get("network_type"):
        where.append("p.network_type = ?")
        params.append(net)
    if refresh := filters.get("min_refresh"):
        where.append("p.refresh_rate_hz >= ?")
        params.append(int(refresh))

    order = _SORTS.get(filters.get("sort") or "latest", _SORTS["latest"])
    page = max(1, int(filters.get("page", 1)))
    per_page = min(60, max(1, int(filters.get("per_page", 24))))

    base_sql = f"""
        FROM phone_variants v
        JOIN smartphones p ON p.phone_id = v.phone_id
        JOIN brands b ON b.brand_id = p.brand_id
        LEFT JOIN (
            SELECT l.variant_id, lh.selling_price AS price, lh.recorded_at, r.retailer_name
            FROM retailer_listings l
            JOIN price_history lh ON lh.listing_id = l.listing_id
            JOIN retailers r ON r.retailer_id = l.retailer_id
            WHERE lh.recorded_at = (
                SELECT MAX(lh2.recorded_at) FROM price_history lh2
                WHERE lh2.listing_id = l.listing_id)
        ) AS price ON price.variant_id = v.variant_id
        WHERE {' AND '.join(where)}
    """
    total = db.query_one(f"SELECT COUNT(*) AS n {base_sql}", tuple(params))["n"]
    rows = db.query_all(
        f"""SELECT v.variant_id, v.variant_name, v.ram_gb, v.storage_gb,
                   p.phone_id, p.model_name, p.processor_name, p.processor_tier,
                   p.primary_camera_mp, p.selfie_camera_mp, p.battery_mah,
                   p.display_type, p.network_type, p.dual_sim, p.brightness_nits,
                   p.charging_watts, p.refresh_rate_hz, p.image_url, p.source_name,
                   b.brand_name, price.price AS price, price.retailer_name,
                   price.recorded_at AS last_price_update
            {base_sql}
            ORDER BY {order}
            LIMIT ? OFFSET ?""",
        tuple(params) + (per_page, (page - 1) * per_page))
    return {
        "page": page, "per_page": per_page, "total": total,
        "total_pages": max(1, -(-total // per_page)),
        "items": [_shape(r) for r in rows],
    }


def latest_phones(limit: int = 8) -> list[dict]:
    rows = db.query_all(
        """SELECT v.variant_id, v.variant_name, v.ram_gb, v.storage_gb,
                  p.phone_id, p.model_name, b.brand_name,
                  p.processor_name, p.battery_mah, p.display_type, p.image_url,
                  best.price, best.retailer_name, best.recorded_at
           FROM smartphones p
           JOIN brands b ON b.brand_id = p.brand_id
           JOIN phone_variants v ON v.phone_id = p.phone_id
           LEFT JOIN (
               SELECT l.variant_id, lh.selling_price AS price, lh.recorded_at, r.retailer_name
               FROM retailer_listings l
               JOIN price_history lh ON lh.listing_id = l.listing_id
               JOIN retailers r ON r.retailer_id = l.retailer_id
               WHERE lh.recorded_at = (
                   SELECT MAX(lh2.recorded_at) FROM price_history lh2
                   WHERE lh2.listing_id = l.listing_id)
           ) best ON best.variant_id = v.variant_id
           WHERE v.variant_id = (
               SELECT MIN(v2.variant_id) FROM phone_variants v2 WHERE v2.phone_id = p.phone_id)
           ORDER BY p.phone_id DESC LIMIT ?""", (limit,))
    return [_shape(r) for r in rows]


def search_phones(q: str, limit: int = 20) -> list[dict]:
    filters = {"q": q, "per_page": limit}
    return list_phones(filters)["items"]


def phone_details(phone_id: int) -> dict | None:
    phone = db.query_one(
        """SELECT p.*, b.brand_name FROM smartphones p
           JOIN brands b ON b.brand_id = p.brand_id WHERE p.phone_id = ?""", (phone_id,))
    if not phone:
        return None
    phone["dual_sim"] = bool(phone["dual_sim"])
    phone["variants"] = []
    for v in db.query_all(
            """SELECT v.*, best.price, best.mrp, best.retailer_name, best.retailer_id,
                      best.product_url, best.availability, best.last_checked
               FROM phone_variants v
               LEFT JOIN (
                   SELECT l.variant_id, lh.selling_price AS price, lh.mrp,
                          r.retailer_name, r.retailer_id, l.product_url,
                          l.availability, l.last_checked
                   FROM retailer_listings l
                   JOIN price_history lh ON lh.listing_id = l.listing_id
                   JOIN retailers r ON r.retailer_id = l.retailer_id
                   WHERE lh.recorded_at = (
                       SELECT MAX(lh2.recorded_at) FROM price_history lh2
                       WHERE lh2.listing_id = l.listing_id)
               ) best ON best.variant_id = v.variant_id
               WHERE v.phone_id = ? ORDER BY v.ram_gb, v.storage_gb""", (phone_id,)):
        phone["variants"].append({
            "variant_id": v["variant_id"], "ram_gb": v["ram_gb"],
            "storage_gb": v["storage_gb"], "variant_name": v["variant_name"],
            "price": v["price"], "mrp": v["mrp"],
            "price_available": v["price"] is not None,
            "retailer": v["retailer_name"], "product_url": v["product_url"],
            "availability": v["availability"], "last_checked": v["last_checked"],
        })
    return phone


def phone_variants(phone_id: int) -> list[dict]:
    return db.query_all(
        "SELECT variant_id, variant_name, ram_gb, storage_gb FROM phone_variants "
        "WHERE phone_id = ? ORDER BY ram_gb, storage_gb", (phone_id,))


def brands() -> list[dict]:
    return db.query_all(
        "SELECT b.brand_id, b.brand_name, COUNT(p.phone_id) AS phone_count "
        "FROM brands b LEFT JOIN smartphones p ON p.brand_id = b.brand_id "
        "GROUP BY b.brand_id, b.brand_name ORDER BY phone_count DESC, b.brand_name")


def _shape(r: dict) -> dict:
    return {
        "variant_id": r["variant_id"], "phone_id": r["phone_id"],
        "brand": r["brand_name"], "model_name": r["model_name"],
        "variant_name": r.get("variant_name"),
        "ram_gb": r["ram_gb"], "storage_gb": r["storage_gb"],
        "processor_name": r.get("processor_name"),
        "processor_tier": r.get("processor_tier"),
        "primary_camera_mp": r.get("primary_camera_mp"),
        "selfie_camera_mp": r.get("selfie_camera_mp"),
        "battery_mah": r.get("battery_mah"), "display_type": r.get("display_type"),
        "network_type": r.get("network_type"), "dual_sim": bool(r.get("dual_sim")),
        "brightness_nits": r.get("brightness_nits"),
        "charging_watts": r.get("charging_watts"),
        "refresh_rate_hz": r.get("refresh_rate_hz"),
        "image_url": r.get("image_url"), "source_name": r.get("source_name"),
        "price": r.get("price"), "price_available": r.get("price") is not None,
        "retailer": r.get("retailer_name"),
        "last_price_update": r.get("last_price_update") or r.get("recorded_at"),
    }
