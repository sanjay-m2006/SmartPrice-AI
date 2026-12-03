#!/usr/bin/env python3
"""
SmartPrice AI — Recommendation engine
================================================================
Ranks REAL catalogue variants (with their latest verified retailer prices)
against user preferences. Mandatory filters (budget, RAM, storage, battery,
5G, display) are hard constraints; the weighted score then measures
preference match:

    price 25% · processor 20% · RAM+storage 15% · battery 10% · display 10%
    camera 10% · charging 5% · connectivity 5%

Weights are configurable via config.RECOMMENDATION_WEIGHTS / env vars.
The match percentage expresses preference fit — it is NOT an objective
quality score, and responses label it accordingly.
"""
from __future__ import annotations

from database import db
import config as cfg

W = cfg.RECOMMENDATION_WEIGHTS


def recommend(preferences: dict) -> dict:
    weights = preferences.pop("_weights", W)
    phones = db.query_all("""
        SELECT v.variant_id, v.variant_name, v.ram_gb, v.storage_gb,
               p.phone_id, p.model_name, b.brand_name,
               p.processor_name, p.processor_tier, p.primary_camera_mp,
               p.selfie_camera_mp, p.battery_mah, p.display_type,
               p.network_type, p.dual_sim, p.brightness_nits,
               p.charging_watts, p.refresh_rate_hz, p.image_url,
               best.price
        FROM phone_variants v
        JOIN smartphones p ON p.phone_id = v.phone_id
        JOIN brands b ON b.brand_id = p.brand_id
        LEFT JOIN (
            SELECT l.variant_id AS vid, lh.selling_price AS price
            FROM retailer_listings l
            JOIN price_history lh ON lh.listing_id = l.listing_id
            WHERE lh.recorded_at = (
                SELECT MAX(recorded_at) FROM price_history
                WHERE listing_id = l.listing_id)
        ) best ON best.vid = v.variant_id
    """)
    phones = [p for p in phones if p["price"] is not None]

    min_budget = preferences.get("min_budget")
    max_budget = preferences.get("max_budget")

    # ---------------- mandatory filters (hard constraints) -------------------
    mandatory_unmet = []
    if min_budget is not None or max_budget is not None:
        lo = float(min_budget) if min_budget is not None else 0
        hi = float(max_budget) if max_budget is not None else float("inf")
        in_budget = [p for p in phones if lo <= p["price"] <= hi]
        if not in_budget:
            mandatory_unmet.append("budget")
        else:
            phones = in_budget
    if preferences.get("min_ram"):
        sel = [p for p in phones if p["ram_gb"] >= int(preferences["min_ram"])]
        if not sel:
            mandatory_unmet.append("minimum RAM")
        else:
            phones = sel
    if preferences.get("min_storage"):
        sel = [p for p in phones if p["storage_gb"] >= int(preferences["min_storage"])]
        if not sel:
            mandatory_unmet.append("minimum storage")
        else:
            phones = sel
    if preferences.get("min_battery"):
        sel = [p for p in phones if p["battery_mah"] >= int(preferences["min_battery"])]
        if not sel:
            mandatory_unmet.append("minimum battery")
        else:
            phones = sel
    if preferences.get("display_type"):
        sel = [p for p in phones if p["display_type"] == preferences["display_type"]]
        if not sel:
            mandatory_unmet.append("display type")
        else:
            phones = sel
    if preferences.get("prefer_5g"):
        sel = [p for p in phones if p["network_type"] == "5G"]
        if not sel:
            mandatory_unmet.append("5G support")
        else:
            phones = sel

    if not phones:
        return {
            "recommendations": [], "near_matches": [],
            "message": ("No phone in the catalogue satisfies all mandatory "
                        "filters (" + ", ".join(mandatory_unmet) + ")."),
            "unmet_filters": mandatory_unmet,
            "note": ("Match percentage expresses preference fit against the user's "
                     "stated preferences, not an objective quality score."),
        }

    # ---------------- preference scoring ------------------------------------
    scored = []
    for p in phones:
        s_price, why = _price_score(p, min_budget, max_budget, weights["price"])
        s_proc, why_proc = _processor_score(p, preferences, weights["processor"])
        s_ram, why_ram = _ram_storage_score(p, preferences, weights["ram_storage"])
        s_bat, why_bat = _battery_score(p, preferences, weights["battery"])
        s_disp, why_disp = _display_score(p, preferences, weights["display"])
        s_cam, why_cam = _camera_score(p, preferences, weights["camera"])
        s_chg, why_chg = _charging_score(p, preferences, weights["charging"])
        s_net, why_net = _connectivity_score(p, preferences, weights["connectivity"])

        total = s_price + s_proc + s_ram + s_bat + s_disp + s_cam + s_chg + s_net
        reasons = [x for x in [why_proc, why_ram, why_bat, why_disp, why_cam, why_chg, why_net] if x]
        if s_price >= weights["price"] * 0.99:
            reasons.insert(0, "price fits the stated budget closely")
        scored.append({
            **p,
            "match_score": round(total * 100, 1),
            "score_breakdown": {
                "price": round(s_price, 3), "processor": round(s_proc, 3),
                "ram_storage": round(s_ram, 3), "battery": round(s_bat, 3),
                "display": round(s_disp, 3), "camera": round(s_cam, 3),
                "charging": round(s_chg, 3), "connectivity": round(s_net, 3),
            },
            "why_recommended": reasons[:4],
        })

    scored.sort(key=lambda x: -x["match_score"])
    response = {
        "recommendations": [_annotate(p) for p in scored[:5]],
        "note": ("Match percentage expresses preference fit against the user's "
                 "stated preferences, not an objective quality score. Prices are "
                 "the latest verified retailer prices in the database."),
    }
    if mandatory_unmet:
        response["near_matches"] = _near_matches(preferences, min_budget, max_budget)
        response["message"] = ("Not every mandatory filter could be satisfied "
                               "(" + ", ".join(mandatory_unmet) + "); showing the "
                               "closest available matches.")
    return response


def _near_matches(preferences, min_budget, max_budget) -> list[dict]:
    """Best available phones ignoring the single most restrictive filter."""
    relaxed = dict(preferences)
    for key in ("min_battery", "min_storage", "min_ram"):
        if relaxed.get(key):
            relaxed.pop(key)
            break
    else:
        if relaxed.get("display_type"):
            relaxed.pop("display_type")
    relaxed["_weights"] = W
    relaxed["min_budget"], relaxed["max_budget"] = min_budget, max_budget
    result = recommend(relaxed)
    return result["recommendations"][:3]


def _annotate(p: dict) -> dict:
    return {
        "variant_id": p["variant_id"], "phone_id": p["phone_id"],
        "brand": p["brand_name"], "model_name": p["model_name"],
        "variant_name": p["variant_name"],
        "image_url": p["image_url"],
        "price": float(p["price"]),
        "match_percentage": p["match_score"],
        "specs": {
            "ram_gb": p["ram_gb"], "storage_gb": p["storage_gb"],
            "processor_name": p["processor_name"], "processor_tier": p["processor_tier"],
            "battery_mah": p["battery_mah"], "display_type": p["display_type"],
            "primary_camera_mp": p["primary_camera_mp"],
            "charging_watts": p["charging_watts"], "network_type": p["network_type"],
            "refresh_rate_hz": p["refresh_rate_hz"],
        },
        "score_breakdown": p["score_breakdown"],
        "why_recommended": p["why_recommended"],
    }


# ------------------------------ scoring helpers ------------------------------
def _price_score(p, min_budget, max_budget, weight):
    """Peak inside the budget window; decays as price drifts outside it."""
    price = p["price"]
    lo = float(min_budget) if min_budget is not None else None
    hi = float(max_budget) if max_budget is not None else None
    if lo is None and hi is None:
        return weight, None
    if lo is not None and hi is not None:
        if lo <= price <= hi:
            mid = (lo + hi) / 2
            # prefer phones comfortably inside the window, not just at the top
            inner = 1 - abs(price - mid) / max(hi - lo, 1) * 0.3
            return weight * max(0.7, inner), None
        over = (price - hi) / hi if price > hi else (lo - price) / lo
        return weight * max(0.0, 0.5 - over), None
    if hi is not None:
        if price <= hi:
            return weight, None
        return weight * max(0.0, 0.5 - (price - hi) / hi), None
    if price >= lo:
        return weight, None
    return weight * max(0.0, 0.5 - (lo - price) / lo), None


def _processor_score(p, preferences, weight):
    tier = p["processor_tier"] or 0
    wanted = preferences.get("preferred_processor_tier")
    if wanted:
        diff = abs(tier - int(wanted))
        return (weight * max(0.0, 1 - diff / 4),
                f"{'matches' if diff == 0 else 'close to'} the requested processor "
                f"performance tier ({tier}/8)")
    return weight * (tier / 8.0), f"{p['processor_name']} (tier {tier}/8)"


def _ram_storage_score(p, preferences, weight):
    ram, storage = p["ram_gb"], p["storage_gb"]
    want_ram = preferences.get("min_ram")
    want_storage = preferences.get("min_storage")
    ram_score = 1.0 if not want_ram else min(1.0, ram / int(want_ram))
    st_score = 1.0 if not want_storage else min(1.0, storage / int(want_storage))
    base = weight * (0.6 * ram_score + 0.4 * st_score)
    bonus = 0.1 * weight if (ram >= 12 and storage >= 256) else 0
    return min(weight, base + bonus), f"{ram}GB RAM / {storage}GB storage"


def _battery_score(p, preferences, weight):
    want = preferences.get("min_battery")
    cap = p["battery_mah"] or 0
    if want:
        return (weight * min(1.0, cap / int(want)),
                f"{cap}mAh battery" if cap >= int(want) else None)
    return weight * min(1.0, cap / 6000.0), f"{cap}mAh battery"


def _display_score(p, preferences, weight):
    score = 0.0
    reasons = []
    want_disp = preferences.get("display_type")
    if want_disp and p["display_type"] == want_disp:
        score += weight * 0.6
        reasons.append(f"{p['display_type']} display")
    elif not want_disp and p["display_type"] in ("AMOLED", "OLED"):
        score += weight * 0.6
        reasons.append(f"{p['display_type']} display")
    want_refresh = preferences.get("min_refresh_rate")
    refresh = p["refresh_rate_hz"] or 60
    if want_refresh:
        score += weight * 0.4 * min(1.0, refresh / int(want_refresh))
    else:
        score += weight * 0.4 * min(1.0, refresh / 120.0)
    if refresh >= 120:
        reasons.append(f"{refresh}Hz refresh rate")
    return min(weight, score), "; ".join(reasons)


def _camera_score(p, preferences, weight):
    want = preferences.get("min_primary_camera_mp")
    main = float(p["primary_camera_mp"] or 0)
    if want:
        return (weight * min(1.0, main / float(want)),
                f"{main:g}MP primary camera" if main >= float(want) else None)
    return weight * min(1.0, main / 108.0), f"{main:g}MP primary camera"


def _charging_score(p, preferences, weight):
    want = preferences.get("min_charging_watts")
    watts = p["charging_watts"] or 0
    if want:
        return (weight * min(1.0, watts / int(want)),
                f"{watts}W fast charging" if watts >= int(want) else None)
    return weight * min(1.0, watts / 100.0), f"{watts}W charging" if watts >= 44 else None


def _connectivity_score(p, preferences, weight):
    score, reason = 0.0, None
    if p["network_type"] == "5G":
        score += weight * 0.7
        reason = "5G ready"
    if p["dual_sim"]:
        score += weight * 0.3
        reason = (reason + " + dual SIM") if reason else "dual SIM"
    return score, reason


# --------------------------- curated category lists ---------------------------
def category_best() -> dict:
    """'Best phone under ₹X' and themed categories from real data."""
    out = {}
    for cap in (10000, 15000, 20000, 25000, 30000):
        out[f"best_under_{cap}"] = _top_by(
            f"SELECT phone.* FROM ({_candidates_sql()}) phone WHERE phone.price <= {cap} "
            "ORDER BY phone.processor_tier DESC, phone.ram_gb DESC, phone.price DESC LIMIT 1",
            f"Best phone under ₹{cap:,}")
    out["best_camera"] = _top_by(
        f"SELECT phone.* FROM ({_candidates_sql()}) phone "
        "ORDER BY phone.primary_camera_mp DESC, phone.selfie_camera_mp DESC, phone.price DESC LIMIT 1",
        "Best camera phone")
    out["best_gaming"] = _top_by(
        f"SELECT phone.* FROM ({_candidates_sql()}) phone "
        "ORDER BY phone.processor_tier DESC, phone.refresh_rate_hz DESC LIMIT 1",
        "Best gaming phone")
    out["best_battery"] = _top_by(
        f"SELECT phone.* FROM ({_candidates_sql()}) phone "
        "ORDER BY phone.battery_mah DESC, phone.charging_watts DESC LIMIT 1",
        "Best battery phone")
    out["best_display"] = _top_by(
        f"""SELECT phone.* FROM ({_candidates_sql()}) phone
            ORDER BY CASE WHEN phone.display_type IN ('AMOLED','OLED') THEN 1 ELSE 0 END DESC,
                     phone.refresh_rate_hz DESC, phone.brightness_nits DESC LIMIT 1""",
        "Best display phone")
    out["best_value"] = _top_by(
        f"""SELECT phone.* FROM ({_candidates_sql()}) phone
            ORDER BY (phone.processor_tier * 1000.0
                      + phone.ram_gb * 40.0 + phone.storage_gb / 8.0
                      + phone.battery_mah / 200.0 + phone.charging_watts / 2.0)
                     / phone.price DESC LIMIT 1""",
        "Best overall value for money")
    return out


def _candidates_sql() -> str:
    return """
        SELECT v.variant_id, p.phone_id, b.brand_name, p.model_name, v.variant_name,
               v.ram_gb, v.storage_gb, p.processor_name, p.processor_tier,
               p.battery_mah, p.display_type, p.primary_camera_mp, p.selfie_camera_mp,
               p.charging_watts, p.refresh_rate_hz, p.network_type, p.image_url,
               best.price
        FROM phone_variants v
        JOIN smartphones p ON p.phone_id = v.phone_id
        JOIN brands b ON b.brand_id = p.brand_id
        JOIN (
            SELECT l.variant_id AS vid, lh.selling_price AS price
            FROM retailer_listings l
            JOIN price_history lh ON lh.listing_id = l.listing_id
            WHERE lh.recorded_at = (
                SELECT MAX(recorded_at) FROM price_history
                WHERE listing_id = l.listing_id)
        ) best ON best.vid = v.variant_id
    """


def _top_by(sql: str, title: str) -> dict | None:
    rows = db.query_all(sql)
    if not rows:
        return None
    p = rows[0]
    return {
        "title": title,
        "variant_id": p["variant_id"], "phone_id": p["phone_id"],
        "brand": p["brand_name"], "model_name": p["model_name"],
        "price": float(p["price"]),
        "specs": {
            "ram_gb": p["ram_gb"], "storage_gb": p["storage_gb"],
            "processor_name": p["processor_name"], "processor_tier": p["processor_tier"],
            "battery_mah": p["battery_mah"], "display_type": p["display_type"],
            "primary_camera_mp": p["primary_camera_mp"],
            "charging_watts": p["charging_watts"],
            "refresh_rate_hz": p["refresh_rate_hz"], "network_type": p["network_type"],
        },
    }
