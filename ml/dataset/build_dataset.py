#!/usr/bin/env python3
"""
SmartPrice AI — Dataset builder
================================================================
Builds the structured ML dataset (ml/dataset/smartphones_india.csv) from a
curated catalogue of REAL smartphone models sold in the Indian market.

DATA PROVENANCE (important, keep this honest):
  * Specifications are compiled from public specification sources
    (GSMArena-style spec sheets) for real, commercially available phones.
  * Prices are APPROXIMATE India street prices in INR, compiled from public
    retail listings, observed around the compilation date (see PRICE_DATE).
    They are suitable for ML training / academic demonstration but are NOT a
    substitute for live retailer prices. Live prices must come from the
    retailer integration (API.SH Reliance Digital) once an API key is set.
  * `source_name` marks where each record came from so the distinction is
    always visible in the app.

Output columns:
  brand, model_name, variant_name, ram_gb, storage_gb, battery_mah,
  primary_camera_mp, selfie_camera_mp, processor_name, processor_tier,
  display_type, network_type, dual_sim, brightness_nits, charging_watts,
  refresh_rate_hz, price_inr, price_date, source_name, price_category

Processor tier = documented 1..8 performance band derived from approximate
AnTuTu v10 benchmark aggregates (public benchmark data):

    tier 1 : < 260k          (entry 4G SoCs: Helio G36, Unisoc T612 ...)
    tier 2 : 260k - 480k     (Helio G85/G88, SD 4s Gen2, Exynos 1330 ...)
    tier 3 : 480k - 720k     (Helio G99, SD 695/6 Gen1, Dimensity 6100+ ...)
    tier 4 : 720k - 950k     (Dimensity 7200/7300/7050, SD 7 Gen3/7s Gen3,
                              Exynos 1380/1480, Apple A15 (iPhone 13) ...)
    tier 5 : 950k - 1.25M    (SD 7+ Gen2, Dimensity 8200/8300/8350,
                              Apple A16, Tensor G3/G4 ...)
    tier 6 : 1.25M - 1.70M   (SD 8s Gen3 / 8+ Gen1 / 8 Gen2, Dimensity 8400,
                              Exynos 2400e, Apple A17 Pro / A18 ...)
    tier 7 : 1.70M - 2.20M   (SD 8 Gen3 / 8s Gen4, Dimensity 9300/9400e,
                              Exynos 2400, Apple A18 Pro / A19 ...)
    tier 8 : > 2.20M         (SD 8 Elite, Dimensity 9400, Apple A19 Pro ...)
"""
import csv
import os
from datetime import date

PRICE_DATE = "2026-11-15"          # dataset compilation / price observation date
SOURCE = "curated_public_listings" # provenance marker (see docstring)

# Price category bands (project-defined, configurable)
PRICE_BANDS = [
    (0, "Below ₹10,000",        0,     9999),
    (1, "₹10,000–₹19,999",      10000, 19999),
    (2, "₹20,000–₹34,999",      20000, 34999),
    (3, "₹35,000–₹49,999",      35000, 49999),
    (4, "₹50,000–₹79,999",      50000, 79999),
    (5, "₹80,000 and above",    80000, 10**9),
]

def price_category(price: int) -> int:
    for cat, _, lo, hi in PRICE_BANDS:
        if lo <= price <= hi:
            return cat
    raise ValueError(f"price out of range: {price}")

# ---------------------------------------------------------------------------
# Curated catalogue of real phones.
# Tuple layout:
# (brand, model, processor, tier, display_type, network, dual_sim,
#  brightness_nits, refresh_hz, battery_mah, primary_mp, selfie_mp,
#  charging_watts, [(ram_gb, storage_gb, price_inr), ...])
# ---------------------------------------------------------------------------
PHONES = [
    # ======================= BUDGET / ENTRY (Class 0-1) =======================
    ("Redmi", "13C", "Helio G85", 2, "IPS LCD", "4G", "Yes",
     600, 90, 5000, 50, 5, 18, [(4, 128, 7699), (6, 128, 8499)]),

    ("Realme", "C61", "Unisoc T612", 1, "IPS LCD", "4G", "Yes",
     625, 90, 5000, 50, 8, 10, [(4, 64, 6499), (6, 128, 7999)]),

    ("Realme", "C65", "Helio G85", 2, "IPS LCD", "4G", "Yes",
     625, 90, 5000, 50, 8, 18, [(4, 128, 7999), (6, 128, 8999)]),

    ("Motorola", "G34 5G", "Snapdragon 695", 3, "IPS LCD", "5G", "Yes",
     700, 120, 5000, 50, 16, 18, [(4, 128, 9499), (8, 128, 10499)]),

    ("Motorola", "G35 5G", "Unisoc T760", 2, "IPS LCD", "5G", "Yes",
     1000, 120, 5000, 50, 16, 18, [(4, 128, 9999), (8, 128, 10999)]),

    ("Motorola", "G45 5G", "Snapdragon 6s Gen 3", 2, "IPS LCD", "5G", "Yes",
     1000, 120, 5000, 50, 16, 18, [(4, 128, 10499), (8, 128, 11499)]),

    ("Xiaomi", "Redmi A4 5G", "Snapdragon 4s Gen 2", 2, "IPS LCD", "5G", "Yes",
     600, 120, 5160, 50, 5, 18, [(4, 128, 8499)]),

    ("Poco", "M6 Pro 5G", "Snapdragon 4 Gen 2", 2, "IPS LCD", "5G", "Yes",
     550, 90, 5000, 50, 8, 18, [(6, 128, 10499), (8, 256, 11999)]),

    ("Samsung", "Galaxy A15 5G", "Dimensity 6100+", 2, "AMOLED", "5G", "Yes",
     800, 90, 5000, 50, 13, 25, [(4, 128, 12999), (8, 128, 13999)]),

    ("Samsung", "Galaxy A16 5G", "Exynos 1330", 2, "AMOLED", "5G", "Yes",
     800, 90, 5000, 50, 13, 25, [(4, 128, 12499), (8, 128, 13499)]),

    ("Samsung", "Galaxy M15 5G", "Dimensity 6100+", 2, "AMOLED", "5G", "Yes",
     800, 90, 6000, 50, 13, 25, [(4, 128, 11499), (6, 128, 12499)]),

    ("Samsung", "Galaxy M35 5G", "Exynos 1380", 3, "AMOLED", "5G", "Yes",
     1000, 120, 6000, 50, 13, 25, [(6, 128, 14999), (8, 128, 16499)]),

    ("Infinix", "Note 40", "Helio G99 Ultimate", 3, "AMOLED", "4G", "Yes",
     1300, 120, 5000, 108, 32, 45, [(8, 256, 11999)]),

    ("Vivo", "T3x 5G", "Snapdragon 6 Gen 1", 3, "IPS LCD", "5G", "Yes",
     1000, 120, 6000, 50, 8, 44, [(4, 128, 12499), (6, 128, 13499)]),

    ("Vivo", "T3 5G", "Dimensity 7200", 4, "AMOLED", "5G", "Yes",
     1800, 120, 5000, 50, 16, 44, [(4, 128, 14999), (8, 128, 16499)]),

    ("iQOO", "Z9x", "Snapdragon 6 Gen 1", 3, "IPS LCD", "5G", "Yes",
     1000, 120, 6000, 50, 8, 44, [(4, 128, 11499), (8, 128, 12999)]),

    ("iQOO", "Z9 5G", "Dimensity 7200", 4, "AMOLED", "5G", "Yes",
     1800, 120, 5000, 50, 16, 44, [(8, 128, 16499), (8, 256, 17999)]),

    ("Poco", "M7 Pro 5G", "Dimensity 7025 Ultra", 3, "AMOLED", "5G", "Yes",
     2100, 120, 5110, 50, 20, 45, [(6, 128, 13499), (8, 256, 14999)]),

    ("Redmi", "Note 13 4G", "Helio G99 Ultra", 3, "AMOLED", "4G", "Yes",
     1300, 120, 5000, 108, 16, 33, [(6, 128, 12499), (8, 256, 14499)]),

    ("Redmi", "Note 13 5G", "Dimensity 6100+", 2, "AMOLED", "5G", "Yes",
     1000, 120, 5000, 108, 16, 33, [(6, 128, 13499), (12, 256, 15999)]),

    ("Realme", "12+ 5G", "Dimensity 7050", 4, "AMOLED", "5G", "Yes",
     2000, 120, 5000, 50, 16, 67, [(8, 256, 15999), (12, 256, 17499)]),

    ("Nothing", "CMF Phone 1", "Dimensity 7300", 4, "AMOLED", "5G", "Yes",
     2000, 120, 5000, 50, 16, 33, [(6, 128, 13999), (8, 128, 14999)]),

    ("Nothing", "CMF Phone 2 Pro", "Dimensity 7300 Pro", 4, "AMOLED", "5G", "Yes",
     3000, 120, 5000, 50, 16, 33, [(8, 128, 15999), (8, 256, 17499)]),

    ("Redmi", "Note 14 5G", "Dimensity 7025 Ultra", 3, "AMOLED", "5G", "Yes",
     1200, 120, 5110, 108, 20, 45, [(6, 128, 14499), (8, 256, 16499)]),

    ("Motorola", "G85 5G", "Snapdragon 6s Gen 3", 2, "OLED", "5G", "Yes",
     1600, 120, 5000, 50, 32, 30, [(8, 128, 14999), (12, 256, 17499)]),

    ("Realme", "Narzo 70 Turbo", "Dimensity 7050", 4, "AMOLED", "5G", "Yes",
     2000, 120, 5000, 50, 16, 45, [(6, 128, 14499), (8, 256, 15999)]),

    ("Redmi", "A3", "Helio G36", 1, "IPS LCD", "4G", "Yes",
     500, 90, 5000, 8, 5, 10, [(3, 64, 6299), (4, 128, 7499)]),

    ("Redmi", "12C", "Helio G85", 2, "IPS LCD", "4G", "Yes",
     500, 60, 5000, 50, 5, 10, [(4, 64, 6499), (6, 128, 7999)]),

    ("Redmi", "12", "Helio G88", 2, "IPS LCD", "4G", "Yes",
     550, 90, 5000, 50, 8, 18, [(4, 128, 8299), (8, 128, 9499)]),

    ("Poco", "C65", "Helio G85", 2, "IPS LCD", "4G", "Yes",
     600, 90, 5000, 50, 8, 18, [(4, 128, 6999), (6, 128, 7999)]),

    ("Poco", "C75 5G", "Snapdragon 4s Gen 2", 2, "IPS LCD", "5G", "Yes",
     620, 120, 5160, 13, 5, 18, [(4, 128, 8499), (6, 128, 9499)]),

    ("Samsung", "Galaxy M14 5G", "Exynos 1330", 2, "IPS LCD", "5G", "Yes",
     450, 90, 6000, 50, 13, 25, [(4, 128, 9499)]),

    ("Samsung", "Galaxy F14 5G", "Exynos 1330", 2, "IPS LCD", "5G", "Yes",
     450, 90, 6000, 50, 13, 25, [(4, 128, 9499), (6, 128, 10499)]),

    ("Redmi", "Note 12", "Snapdragon 685", 3, "AMOLED", "4G", "Yes",
     1200, 120, 5000, 48, 13, 33, [(6, 128, 10999), (8, 128, 11999)]),

    ("Samsung", "Galaxy S23", "Snapdragon 8 Gen 2", 6, "AMOLED", "5G", "Yes",
     1750, 120, 3900, 50, 12, 25, [(8, 128, 46999), (8, 256, 49999)]),

    ("Realme", "GT 6", "Snapdragon 8s Gen 3", 6, "AMOLED", "5G", "Yes",
     6000, 120, 5500, 50, 32, 120, [(8, 256, 39999), (16, 512, 45999)]),

    ("Google", "Pixel 8", "Tensor G3", 5, "OLED", "5G", "No",
     2000, 120, 4575, 50, 10, 27, [(8, 128, 52999), (8, 256, 58999)]),

    ("Google", "Pixel 9 Pro XL", "Tensor G4", 5, "OLED", "5G", "No",
     3000, 120, 5060, 50, 48, 37, [(16, 128, 104999), (16, 256, 114999)]),

    # ====================== UPPER MID RANGE (Class 2-3) ======================
    ("Poco", "X6", "Snapdragon 7s Gen 2", 4, "AMOLED", "5G", "Yes",
     1800, 120, 5000, 64, 16, 67, [(8, 256, 19499), (12, 512, 22499)]),

    ("Poco", "X6 Pro", "Dimensity 8300 Ultra", 5, "AMOLED", "5G", "Yes",
     1800, 120, 5000, 64, 16, 67, [(8, 256, 22499), (12, 512, 25999)]),

    ("Poco", "X7 Pro", "Dimensity 8400 Ultra", 6, "AMOLED", "5G", "Yes",
     3200, 120, 6000, 50, 20, 90, [(8, 256, 25499), (12, 512, 28999)]),

    ("Poco", "F6", "Snapdragon 8s Gen 3", 6, "AMOLED", "5G", "Yes",
     2400, 120, 5000, 50, 20, 90, [(8, 256, 23999), (12, 512, 27499)]),

    ("Poco", "F7", "Snapdragon 8s Gen 4", 7, "AMOLED", "5G", "Yes",
     3200, 120, 7550, 50, 20, 90, [(12, 256, 30999), (12, 512, 33499)]),

    ("Redmi", "Note 14 Pro 5G", "Dimensity 7300 Ultra", 4, "AMOLED", "5G", "Yes",
     3000, 120, 5500, 50, 20, 45, [(8, 128, 22999), (8, 256, 24999)]),

    ("Redmi", "Note 14 Pro+ 5G", "Snapdragon 7s Gen 3", 4, "AMOLED", "5G", "Yes",
     3000, 120, 6200, 50, 32, 90, [(8, 256, 27999), (12, 512, 31999)]),

    ("Realme", "12 Pro+", "Snapdragon 7s Gen 2", 4, "AMOLED", "5G", "Yes",
     2000, 120, 5000, 64, 32, 67, [(8, 256, 26999), (12, 256, 28999)]),

    ("Realme", "13 Pro+", "Snapdragon 7s Gen 2", 4, "AMOLED", "5G", "Yes",
     2000, 120, 5200, 50, 32, 80, [(8, 256, 28999), (12, 512, 31999)]),

    ("Realme", "14 Pro+", "Snapdragon 7s Gen 3", 4, "AMOLED", "5G", "Yes",
     3000, 120, 6000, 50, 32, 80, [(8, 256, 27999), (12, 512, 30999)]),

    ("Realme", "GT 6T", "Snapdragon 7+ Gen 3", 6, "AMOLED", "5G", "Yes",
     6000, 120, 5500, 50, 32, 120, [(8, 256, 26999), (12, 256, 29999)]),

    ("iQOO", "Neo 9 Pro", "Snapdragon 8 Gen 2", 6, "AMOLED", "5G", "Yes",
     3000, 144, 5160, 50, 16, 120, [(8, 256, 27999), (12, 256, 29999)]),

    ("iQOO", "Neo 10R", "Snapdragon 8s Gen 3", 6, "AMOLED", "5G", "Yes",
     4500, 120, 6400, 50, 32, 80, [(8, 256, 25999), (12, 256, 28999)]),

    ("OnePlus", "Nord CE4", "Snapdragon 7 Gen 3", 4, "AMOLED", "5G", "Yes",
     2150, 120, 5500, 50, 16, 100, [(8, 128, 21999), (8, 256, 23999)]),

    ("OnePlus", "Nord 4", "Snapdragon 7s Gen 3", 4, "AMOLED", "5G", "Yes",
     2100, 120, 5500, 50, 16, 100, [(8, 128, 26499), (12, 256, 29499)]),

    ("OnePlus", "Nord 5", "Snapdragon 8s Gen 3", 6, "AMOLED", "5G", "Yes",
     1800, 144, 6800, 50, 32, 80, [(8, 256, 29999), (12, 256, 32999)]),

    ("Nothing", "Phone 2a", "Dimensity 7200 Pro", 4, "AMOLED", "5G", "Yes",
     1300, 120, 5000, 50, 32, 45, [(8, 128, 19499), (12, 256, 22499)]),

    ("Nothing", "Phone 3a", "Snapdragon 7s Gen 3", 4, "AMOLED", "5G", "Yes",
     3000, 120, 5000, 50, 32, 50, [(8, 128, 21999), (8, 256, 23999)]),

    ("Nothing", "Phone 3a Pro", "Snapdragon 7s Gen 3", 4, "AMOLED", "5G", "Yes",
     3000, 120, 5000, 50, 50, 50, [(8, 128, 25999), (12, 256, 28999)]),

    ("Samsung", "Galaxy A35 5G", "Exynos 1380", 3, "AMOLED", "5G", "Yes",
     1000, 120, 5000, 50, 13, 25, [(6, 128, 20499), (8, 256, 23499)]),

    ("Samsung", "Galaxy A55 5G", "Exynos 1480", 4, "AMOLED", "5G", "Yes",
     1000, 120, 5000, 50, 32, 25, [(8, 128, 24499), (8, 256, 26499)]),

    ("Samsung", "Galaxy A56 5G", "Exynos 1580", 4, "AMOLED", "5G", "Yes",
     1200, 120, 5000, 50, 12, 45, [(8, 128, 34999), (12, 256, 37999)]),

    ("Motorola", "Edge 50 Fusion", "Snapdragon 7s Gen 2", 4, "OLED", "5G", "Yes",
     1600, 144, 5000, 50, 32, 68, [(8, 128, 20999), (12, 256, 23499)]),

    ("Motorola", "Edge 50 Pro", "Snapdragon 7 Gen 3", 4, "OLED", "5G", "Yes",
     2000, 144, 4500, 50, 32, 125, [(8, 256, 25499), (12, 256, 27999)]),

    ("Motorola", "Edge 60 Pro", "Dimensity 8350 Extreme", 5, "OLED", "5G", "Yes",
     4500, 120, 6000, 50, 50, 90, [(8, 256, 29999), (12, 512, 32999)]),

    ("Oppo", "Reno 12", "Dimensity 7300 Energy", 4, "AMOLED", "5G", "Yes",
     1200, 120, 5000, 50, 32, 80, [(8, 256, 26999), (12, 512, 29999)]),

    ("Oppo", "Reno 13", "Dimensity 8350", 5, "AMOLED", "5G", "Yes",
     1200, 120, 5600, 50, 32, 80, [(8, 256, 29999), (12, 512, 32999)]),

    ("Oppo", "Reno 13 Pro", "Dimensity 8350", 5, "AMOLED", "5G", "Yes",
     1200, 120, 5800, 50, 50, 80, [(12, 512, 36999)]),

    ("Vivo", "V40", "Snapdragon 7 Gen 3", 4, "AMOLED", "5G", "Yes",
     4500, 120, 5500, 50, 50, 80, [(8, 128, 31999), (8, 256, 34999)]),

    ("Vivo", "V50", "Snapdragon 7 Gen 3", 4, "AMOLED", "5G", "Yes",
     4500, 120, 6000, 50, 50, 90, [(8, 128, 32999), (12, 256, 36999)]),

    ("iQOO", "Z10", "Snapdragon 7s Gen 3", 4, "AMOLED", "5G", "Yes",
     2000, 120, 7300, 50, 32, 90, [(8, 128, 21999), (8, 256, 23999)]),

    ("iQOO", "Z10 Turbo", "Snapdragon 8s Gen 4", 7, "AMOLED", "5G", "Yes",
     3200, 144, 7000, 50, 32, 120, [(12, 256, 30999)]),

    ("Xiaomi", "14 Civi", "Snapdragon 8s Gen 3", 6, "OLED", "5G", "Yes",
     3000, 120, 4700, 50, 32, 67, [(8, 256, 35999), (12, 512, 39999)]),

    ("Nothing", "Phone 2", "Snapdragon 8+ Gen 1", 6, "OLED", "5G", "Yes",
     1600, 120, 4700, 50, 32, 45, [(8, 128, 31999), (12, 512, 36999)]),

    ("Vivo", "T4 Pro", "Snapdragon 7s Gen 4", 4, "AMOLED", "5G", "Yes",
     4500, 120, 6500, 50, 50, 90, [(8, 256, 31499), (12, 256, 33999)]),

    ("Realme", "GT 7", "Dimensity 9400e", 7, "AMOLED", "5G", "Yes",
     6000, 120, 7000, 50, 32, 120, [(12, 256, 39999), (12, 512, 42999)]),

    # ========================= PREMIUM (Class 3-5) ==========================
    ("OnePlus", "13R", "Snapdragon 8 Gen 3", 7, "AMOLED", "5G", "Yes",
     4500, 120, 6000, 50, 16, 80, [(12, 256, 39999), (16, 512, 44999)]),

    ("Samsung", "Galaxy S24 FE", "Exynos 2400e", 6, "AMOLED", "5G", "Yes",
     1900, 120, 4700, 50, 10, 25, [(8, 256, 39999), (12, 512, 45999)]),

    ("Google", "Pixel 8a", "Tensor G3", 5, "OLED", "5G", "No",
     2000, 120, 4492, 64, 13, 18, [(8, 128, 44999), (8, 256, 49999)]),

    ("Google", "Pixel 9a", "Tensor G4", 5, "OLED", "5G", "No",
     2700, 120, 5100, 48, 13, 23, [(8, 128, 49999), (8, 256, 54999)]),

    ("Google", "Pixel 9", "Tensor G4", 5, "OLED", "5G", "No",
     3000, 120, 4700, 50, 10, 27, [(12, 128, 69999), (12, 256, 74999)]),

    ("Google", "Pixel 9 Pro", "Tensor G4", 5, "OLED", "5G", "No",
     3000, 120, 4700, 50, 48, 27, [(16, 128, 99999), (16, 256, 109999)]),

    ("Apple", "iPhone 13", "Apple A15 Bionic", 4, "OLED", "5G", "No",
     1200, 60, 3240, 12, 12, 20, [(4, 128, 41499), (4, 256, 50499)]),

    ("Apple", "iPhone 14", "Apple A15 Bionic", 5, "OLED", "5G", "No",
     1200, 60, 3279, 12, 12, 20, [(6, 128, 49999), (6, 256, 59999)]),

    ("Apple", "iPhone 15", "Apple A16 Bionic", 5, "OLED", "5G", "No",
     2000, 60, 3349, 48, 12, 20, [(6, 128, 57499), (6, 256, 67499)]),

    ("Apple", "iPhone 15 Pro", "Apple A17 Pro", 6, "OLED", "5G", "No",
     2000, 120, 4441, 48, 12, 20, [(8, 256, 84999), (8, 512, 104999)]),

    ("Apple", "iPhone 16", "Apple A18", 6, "OLED", "5G", "No",
     2000, 60, 3561, 48, 12, 20, [(8, 128, 64999), (8, 256, 74999)]),

    ("Apple", "iPhone 16e", "Apple A18", 6, "OLED", "5G", "No",
     2000, 60, 4005, 48, 12, 20, [(8, 128, 52999)]),

    ("Apple", "iPhone 16 Pro", "Apple A18 Pro", 7, "OLED", "5G", "No",
     2000, 120, 3582, 48, 12, 20, [(8, 128, 94999), (8, 256, 104999), (8, 512, 124999)]),

    ("Apple", "iPhone 16 Pro Max", "Apple A18 Pro", 7, "OLED", "5G", "No",
     2000, 120, 4685, 48, 12, 20, [(8, 256, 114999), (8, 512, 134999)]),

    ("Apple", "iPhone 17", "Apple A19", 7, "OLED", "5G", "No",
     3000, 120, 3692, 48, 18, 25, [(8, 128, 82900), (8, 256, 92900)]),

    ("Apple", "iPhone 17 Pro", "Apple A19 Pro", 8, "OLED", "5G", "No",
     3000, 120, 4252, 48, 18, 30, [(8, 256, 134900), (8, 512, 154900)]),

    ("Samsung", "Galaxy S24", "Exynos 2400", 6, "AMOLED", "5G", "Yes",
     2600, 120, 4000, 50, 12, 25, [(8, 256, 46999), (8, 512, 52999)]),

    ("Samsung", "Galaxy S24+", "Exynos 2400", 6, "AMOLED", "5G", "Yes",
     2600, 120, 4900, 50, 12, 45, [(12, 256, 59999), (12, 512, 67999)]),

    ("Samsung", "Galaxy S24 Ultra", "Snapdragon 8 Gen 3", 7, "AMOLED", "5G", "Yes",
     2600, 120, 5000, 200, 12, 45, [(12, 256, 89999), (12, 512, 99999)]),

    ("Samsung", "Galaxy S25", "Snapdragon 8 Elite", 8, "AMOLED", "5G", "Yes",
     2600, 120, 4000, 50, 12, 25, [(8, 256, 69999), (12, 512, 79999)]),

    ("Samsung", "Galaxy S25+", "Snapdragon 8 Elite", 8, "AMOLED", "5G", "Yes",
     2600, 120, 4900, 50, 12, 45, [(12, 256, 79999)]),

    ("Samsung", "Galaxy S25 Ultra", "Snapdragon 8 Elite", 8, "AMOLED", "5G", "Yes",
     2600, 120, 5000, 200, 12, 45, [(12, 256, 116999), (16, 512, 130999)]),

    ("Samsung", "Galaxy Z Flip6", "Snapdragon 8 Gen 3", 7, "AMOLED", "5G", "Yes",
     2600, 120, 4000, 50, 10, 25, [(12, 256, 74999), (12, 512, 84999)]),

    ("OnePlus", "12R", "Snapdragon 8 Gen 2", 6, "AMOLED", "5G", "Yes",
     4500, 120, 5500, 50, 16, 100, [(8, 128, 32999), (16, 256, 38999)]),

    ("OnePlus", "12", "Snapdragon 8 Gen 3", 7, "AMOLED", "5G", "Yes",
     4500, 120, 5400, 50, 32, 100, [(12, 256, 52999), (16, 512, 59999)]),

    ("OnePlus", "13", "Snapdragon 8 Elite", 8, "AMOLED", "5G", "Yes",
     4500, 120, 6000, 50, 32, 100, [(12, 256, 64999), (16, 512, 74999)]),

    ("OnePlus", "13s", "Snapdragon 8 Elite", 8, "AMOLED", "5G", "Yes",
     1600, 120, 6265, 50, 32, 80, [(12, 256, 54999), (16, 512, 59999)]),

    ("iQOO", "13", "Snapdragon 8 Elite", 8, "AMOLED", "5G", "Yes",
     2000, 144, 6000, 50, 32, 120, [(12, 256, 54999), (16, 512, 63999)]),

    ("Xiaomi", "15", "Snapdragon 8 Elite", 8, "OLED", "5G", "Yes",
     3200, 120, 5240, 50, 32, 90, [(12, 256, 64999), (12, 512, 69999)]),

    ("Xiaomi", "14 Ultra", "Snapdragon 8 Gen 3", 7, "AMOLED", "5G", "Yes",
     3000, 120, 5000, 50, 32, 90, [(16, 512, 99999)]),

    ("Xiaomi", "15 Ultra", "Snapdragon 8 Elite", 8, "AMOLED", "5G", "Yes",
     3200, 120, 5410, 50, 32, 90, [(16, 512, 109999)]),

    ("Vivo", "X200", "Dimensity 9400", 8, "AMOLED", "5G", "Yes",
     4500, 120, 5800, 50, 32, 90, [(12, 256, 65999), (16, 512, 71999)]),

    ("Vivo", "X200 Pro", "Dimensity 9400", 8, "AMOLED", "5G", "Yes",
     4500, 120, 6000, 200, 32, 90, [(16, 512, 94999)]),

    ("Oppo", "Find X8", "Dimensity 9400", 8, "AMOLED", "5G", "Yes",
     4500, 120, 5630, 50, 32, 80, [(12, 256, 79999), (16, 512, 89999)]),

    ("Oppo", "Find X8 Pro", "Dimensity 9400", 8, "AMOLED", "5G", "Yes",
     4500, 120, 5910, 50, 32, 80, [(16, 512, 94999)]),

    ("Nothing", "Phone 3", "Snapdragon 8s Gen 4", 7, "AMOLED", "5G", "Yes",
     3000, 120, 5500, 50, 50, 65, [(12, 256, 74999), (16, 512, 84999)]),

    ("Samsung", "Galaxy Z Fold6", "Snapdragon 8 Gen 3", 7, "AMOLED", "5G", "Yes",
     2600, 120, 4400, 50, 10, 25, [(12, 256, 129999), (12, 512, 139999)]),

    ("Honor", "200 Pro", "Snapdragon 8s Gen 3", 6, "AMOLED", "5G", "Yes",
     4000, 120, 5200, 50, 50, 100, [(12, 256, 42999), (12, 512, 46999)]),

    ("Asus", "ROG Phone 8", "Snapdragon 8 Gen 3", 7, "AMOLED", "5G", "Yes",
     2500, 120, 5500, 50, 32, 65, [(16, 256, 72999), (16, 512, 84999)]),
]

# ---------------------------------------------------------------------------
def build_rows():
    """Expand the phone catalogue into one row per RAM/storage variant."""
    rows = []
    for (brand, model, proc, tier, disp, net, dsim, bright, refresh,
         battery, pcam, scam, charge, variants) in PHONES:
        for ram, storage, price in variants:
            rows.append({
                "brand": brand,
                "model_name": model,
                "variant_name": f"{brand} {model} ({ram}GB/{storage}GB)",
                "ram_gb": ram,
                "storage_gb": storage,
                "battery_mah": battery,
                "primary_camera_mp": pcam,
                "selfie_camera_mp": scam,
                "processor_name": proc,
                "processor_tier": tier,
                "display_type": disp,
                "network_type": net,
                "dual_sim": dsim,
                "brightness_nits": bright,
                "charging_watts": charge,
                "refresh_rate_hz": refresh,
                "price_inr": price,
                "price_date": PRICE_DATE,
                "source_name": SOURCE,
                "price_category": price_category(price),
            })
    return rows


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(out_dir, "smartphones_india.csv")
    rows = build_rows()

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # quick sanity report
    from collections import Counter
    print(f"Phones: {len(PHONES)} models -> {len(rows)} variant rows")
    print("Rows per price class:", dict(sorted(Counter(r['price_category'] for r in rows).items())))
    print("Brands:", dict(Counter(r['brand'] for r in rows)))
    print(f"Saved -> {out_path}")


if __name__ == "__main__":
    main()
