#!/usr/bin/env python3
"""
SmartPrice AI — Database seeding
================================================================
Ingests the curated real dataset (ml/dataset/smartphones_india.csv) into the
database with full provenance:

  retailers
    * "Public Compiled Listings"  — source of every seeded price. These are
      approximate India street prices compiled from public retail listings on
      the dataset's price_date. NOT live retailer prices.
    * "Reliance Digital"          — real retailer row created in advance for
      the API.SH integration; it has no seeded listings until the provider
      returns real ones (external_listing_id stays NULL for compiled rows).

  price_history — one verified observation per variant at the dataset's
      price_date. With --demo-history the script ADDITIONALLY inserts a few
      clearly-labelled simulated observations (offer_description starting
      with '[demo]') so the history charts have data in offline demos. Demo
      rows are marked and can be filtered out by their description.

Usage:
  python3 seed.py [--reset] [--demo-history]
"""
from __future__ import annotations

import os
import random
import sys
from datetime import datetime, timedelta

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import pandas as pd  # noqa: E402
import config as cfg  # noqa: E402
from database import db  # noqa: E402


def reset(cur) -> None:
    for table in ("price_history", "retailer_listings", "prediction_history",
                  "sync_logs", "phone_variants", "smartphones", "retailers", "brands"):
        cur.execute(f"DELETE FROM {table}")


def q1(cur, sql: str, params: tuple = ()):
    cur.execute(sql, params)
    row = cur.fetchone()
    return dict(row) if row is not None else None


def main() -> None:
    demo_history = "--demo-history" in sys.argv
    df = pd.read_csv(cfg.DATASET_CSV)
    print(f"Seeding from {cfg.DATASET_CSV} ({len(df)} variant rows)")

    conn = db.get_connection()
    conn.row_factory = db.sqlite3.Row
    cur = conn.cursor()
    try:
        if "--reset" in sys.argv:
            reset(cur)

        # ---- smartphones + variants -----------------------------------------
        def brand_id(name: str) -> int:
            row = q1(cur, "SELECT brand_id FROM brands WHERE brand_name = ?", (name,))
            if row:
                return row["brand_id"]
            cur.execute("INSERT INTO brands (brand_name) VALUES (?)", (name,))
            return cur.lastrowid

        for (brand, model), group in df.groupby(["brand", "model_name"]):
            first = group.iloc[0]
            cur.execute(
                f"""{db.INSERT_IGNORE} INTO smartphones
                   (brand_id, model_name, processor_name, processor_tier,
                    primary_camera_mp, selfie_camera_mp, battery_mah, display_type,
                    network_type, dual_sim, brightness_nits, charging_watts,
                    refresh_rate_hz, image_url, release_date, source_name,
                    external_device_id, last_specs_update)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (brand_id(brand), model, first["processor_name"],
                 int(first["processor_tier"]), float(first["primary_camera_mp"]),
                 float(first["selfie_camera_mp"]), int(first["battery_mah"]),
                 first["display_type"], first["network_type"],
                 1 if first["dual_sim"] == "Yes" else 0,
                 int(first["brightness_nits"]), int(first["charging_watts"]),
                 int(first["refresh_rate_hz"]), None, None,
                 first["source_name"], None,
                 first["price_date"]))
            phone = q1(cur, "SELECT phone_id FROM smartphones "
                            "WHERE brand_id = ? AND model_name = ?",
                       (brand_id(brand), model))
            for _, row in group.iterrows():
                cur.execute(
                    f"""{db.INSERT_IGNORE} INTO phone_variants
                       (phone_id, ram_gb, storage_gb, variant_name)
                       VALUES (?, ?, ?, ?)""",
                    (phone["phone_id"], int(row["ram_gb"]), int(row["storage_gb"]),
                     row["variant_name"]))

        # ---- retailers -------------------------------------------------------
        cur.execute(f"{db.INSERT_IGNORE} INTO retailers (retailer_name, website) "
                    "VALUES (?, ?)", ("Public Compiled Listings", None))
        cur.execute(f"{db.INSERT_IGNORE} INTO retailers (retailer_name, website) "
                    "VALUES (?, ?)", ("Reliance Digital", "https://www.reliancedigital.in/"))
        compiled = q1(cur, "SELECT retailer_id FROM retailers "
                           "WHERE retailer_name = 'Public Compiled Listings'")

        # ---- listings + one verified price observation -----------------------
        for _, row in df.iterrows():
            variant = q1(cur, "SELECT variant_id FROM phone_variants WHERE variant_name = ?",
                         (row["variant_name"],))
            if not variant:
                continue
            cur.execute(
                f"""{db.INSERT_IGNORE} INTO retailer_listings
                   (variant_id, retailer_id, external_listing_id, product_url,
                    availability, last_checked)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (variant["variant_id"], compiled["retailer_id"], None, None,
                 "in_stock", row["price_date"]))
            listing = q1(cur, "SELECT listing_id FROM retailer_listings "
                              "WHERE variant_id = ? AND retailer_id = ?",
                         (variant["variant_id"], compiled["retailer_id"]))
            cur.execute(
                """INSERT INTO price_history
                   (listing_id, selling_price, mrp, offer_description, recorded_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (listing["listing_id"], float(row["price_inr"]), None,
                 f"Compiled from public retail listings (source: {row['source_name']})",
                 row["price_date"]))

        # ---- optional demo history (clearly marked) --------------------------
        if demo_history:
            random.seed(42)
            cur.execute("""SELECT l.listing_id, lh.selling_price
                           FROM retailer_listings l
                           JOIN (SELECT listing_id, selling_price FROM price_history
                                 WHERE offer_description LIKE 'Compiled%') lh
                             ON lh.listing_id = l.listing_id""")
            listings = [dict(r) for r in cur.fetchall()]
            added = 0
            base_date = datetime.strptime(str(df["price_date"].iloc[0]), "%Y-%m-%d")
            for l in listings:
                base = float(l["selling_price"])
                for weeks_ago in (12, 8, 4):
                    drift = random.uniform(-0.045, 0.045)
                    price = round(base * (1 - drift * (weeks_ago / 4)), 0)
                    when = base_date - timedelta(weeks=weeks_ago)
                    cur.execute(
                        """INSERT INTO price_history
                           (listing_id, selling_price, mrp, offer_description, recorded_at)
                           VALUES (?, ?, ?, ?, ?)""",
                        (l["listing_id"], price, None,
                         "[demo] simulated price observation — not a verified "
                         "retailer price", when.strftime("%Y-%m-%d %H:%M:%S")))
                    added += 1
            print(f"Added {added} clearly-labelled demo price observations")

        # ---- sync log --------------------------------------------------------
        cur.execute(
            "INSERT INTO sync_logs (provider, sync_type, status, records_updated, "
            "error_message, synced_at) VALUES (?, ?, ?, ?, ?, ?)",
            ("seed:curated_dataset", "initial_seed", "completed",
             int(len(df)), None, datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")))

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

    counts = {t: db.query_one(f"SELECT COUNT(*) AS n FROM {t}")["n"]
              for t in ("brands", "smartphones", "phone_variants", "retailers",
                        "retailer_listings", "price_history")}
    print("Seeded:", counts)


if __name__ == "__main__":
    main()
