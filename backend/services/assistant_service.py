#!/usr/bin/env python3
"""
SmartPrice AI — AI mobile assistant (local NLU engine, context-aware)
=====================================================================
Upgraded intent engine for the full stack — mirrors scripts/assistant_engine.js
used by the offline demo: ~50 intents with fuzzy phone matching, budget/spec
parsing, per-session follow-up memory, safe math evaluation, unit conversion,
and a knowledge base for specs / ML / project / general (timeless) questions.
Every phone fact is grounded in the real catalogue; every category claim runs
the actual trained pipeline. Works fully offline.
"""
from __future__ import annotations

import ast
import math
import re

from database import db

CLASS_LABELS = [
    "Below ₹10,000", "₹10,000–₹19,999", "₹20,000–₹34,999",
    "₹35,000–₹49,999", "₹50,000–₹79,999", "₹80,000 and above",
]

TIER_NOTES = {
    1: "entry-level (basic apps, calls, light social media)",
    2: "entry (smooth everyday use, light gaming)",
    3: "upper entry (decent gaming at medium settings)",
    4: "upper entry / lower mid (solid all-round performance)",
    5: "mid-range (heavy gaming capable)",
    6: "upper mid (near-flagship performance)",
    7: "flagship-class (heavy gaming, sustained load)",
    8: "top flagship (best available performance)",
}

BRAND_ALIASES = {
    "iphone": "Apple", "ios": "Apple", "galaxy": "Samsung", "pixel": "Google",
    "redmi": "Redmi", "mi": "Xiaomi", "xiaomi": "Xiaomi", "xiomi": "Xiaomi",
    "shaomi": "Xiaomi", "poco": "Poco", "realme": "Realme", "oneplus": "OnePlus",
    "oppo": "Oppo", "vivo": "Vivo", "iqoo": "iQOO", "moto": "Motorola",
    "motorola": "Motorola", "nothing": "Nothing", "infinix": "Infinix",
    "honor": "Honor", "asus": "Asus", "rog": "Asus", "tecno": "Tecno",
}

JOKES = [
    "Why did the smartphone go to therapy? It lost touch with its home button.",
    "I told my phone I needed more storage. It deleted my favourite apps. Thanks, I guess.",
    "Never play hide and seek with a phone — its ringtone always gives it away.",
    "My phone's battery lasts a full day… if the day is about four hours long.",
]

# ---------------------------------------------------------------------------
# knowledge base (same catalogue as the demo engine)
# ---------------------------------------------------------------------------
KB = [
    {"keys": ["ram", "random access memory"], "a": "**RAM** keeps your open apps in memory. 4GB suits calls and social apps, 6-8GB is the comfortable mainstream today, 12GB+ is for heavy gaming and multitasking. In this catalogue RAM ranges from 2GB budget devices to 16GB flagships."},
    {"keys": ["storage", "internal memory", "rom", "ufs", "emmc"], "a": "**Internal storage** holds apps, photos and videos. 128GB is the practical minimum today, 256GB+ suits heavy video shooting. The model treats storage as one of its strongest price drivers after the chipset."},
    {"keys": ["battery", "mah"], "a": "**Battery capacity (mAh)** - 4500-5000mAh is the modern standard for a full day, 5500mAh+ suits heavy users. Capacity alone isn't runtime: chipset efficiency and display type matter equally. This catalogue runs ~3000-7500mAh."},
    {"keys": ["charging", "watt", "fast charge", "quick charge", "vooc"], "a": "**Charging speed (W)** - 18W gives roughly 0-50% in 30min on a 5000mAh cell, 67W a full charge in under an hour, 120W+ about 20 minutes. Beyond 100W real-world gains shrink and heat rises. This catalogue records 10-240W."},
    {"keys": ["amoled", "oled"], "a": "**AMOLED/OLED** panels light each pixel individually: true blacks, high contrast, HDR-friendly, brighter peaks (this catalogue tracks 450-6000 nits). Most phones above ₹15,000 here are AMOLED/OLED; **IPS LCD** is cheaper with lower contrast."},
    {"keys": ["ips", "lcd"], "a": "**IPS LCD** uses a constant backlight: lower contrast than OLED but no burn-in risk and lower cost. Fine for budget phones; the model still prices AMOLED panels higher at equal specs."},
    {"keys": ["refresh", "hz"], "a": "**Refresh rate (Hz)** is how often the screen redraws each second. 60Hz basic, 90Hz smoother, 120Hz today's standard, 144-165Hz for esports. This catalogue carries 60-165Hz."},
    {"keys": ["nits", "brightness"], "a": "**Peak brightness (nits)** decides outdoor legibility and HDR punch: ~450-600 nits basic, 800-1200 comfortably readable in Indian sun, 2000+ enables true HDR highlights. 'Peak' is a small-window burst figure, not sustained full-screen."},
    {"keys": ["megapixel", "camera", "ois", "sensor"], "a": "**Camera (MP)** - megapixels are resolution, not quality: sensor size, aperture, OIS and processing matter more. 12-16MP with a good sensor beats 108MP with a weak one. This catalogue tracks main and selfie resolution."},
    {"keys": ["5g", "network", "4g", "3g"], "a": "**Network support** - 5G future-proofs for Indian networks, 4G phones are cheaper and fine where coverage is thin. Everything above ₹20,000 in this catalogue is 5G-capable; the model prices 5G as a meaningful premium."},
    {"keys": ["dual sim", "esim", "sim"], "a": "**Dual SIM** runs two numbers at once - standard across most Indian-market phones here. The predictor takes Dual SIM as a Yes/No input."},
    {"keys": ["processor", "chipset", "soc", "snapdragon", "dimensity", "exynos", "tensor", "unisoc", "helio"], "a": "**The chipset is the phone's brain** - it drives speed, gaming, camera processing and efficiency. This project maps every chipset to a documented **1-8 performance tier** from public benchmark aggregates: 1-2 entry, 3-4 upper entry, 5 mid-range, 6 upper-mid, 7-8 flagship. The tier is the single strongest price predictor."},
    {"keys": ["tier", "performance tier"], "a": "The **processor tier (1-8)** is this project's own ordinal feature from public benchmark aggregates: 1-2 entry, 3-4 upper entry, 5 mid-range, 6 upper-mid, 7-8 flagship. It lets the model use chipset quality as a clean numeric feature."},
    {"keys": ["gaming phone", "gaming"], "a": "For gaming, rank by **chipset tier first**, then refresh rate, then cooling/charging. Tier 6+ handles heavy titles at high settings; tier 4-5 is comfortable at medium. Ask *\"best gaming phone under 30000\"* for a dataset-backed shortlist."},
    {"keys": ["logistic regression"], "a": "**Logistic regression** learns a weight per feature, sums them and squashes through a softmax into class probabilities. Fast, fully interpretable, and - tuned with class weighting - it won this project's group-split evaluation, so it's the deployed model."},
    {"keys": ["softmax"], "a": "**Softmax** converts raw scores for all six classes into probabilities that sum to 1 - that's the probability distribution shown under every prediction."},
    {"keys": ["knn", "k nearest"], "a": "**K-Nearest Neighbours** classifies by the majority class of the k most similar training phones. Simple but sensitive to scaling; it lagged the linear and ensemble models here."},
    {"keys": ["svm", "support vector"], "a": "**Support Vector Machine** finds class boundaries with the widest margin. With an RBF kernel it captures non-linear boundaries but trains slower and explains less than the deployed model."},
    {"keys": ["random forest", "ensemble"], "a": "**Random Forest** averages hundreds of decision trees on random feature/data subsets - robust and non-linear, ranked among the top performers, but less directly interpretable than logistic regression."},
    {"keys": ["decision tree"], "a": "**A decision tree** splits features into if/else rules (e.g. tier >= 7 -> premium). A single tree overfits easily; here it was weaker than the forest and the tuned logistic model."},
    {"keys": ["shap", "contrib", "explainab"], "a": "**SHAP (SHapley Additive exPlanations)** attributes the prediction to features fairly, like splitting a bill among players. The app shows global importances and per-prediction local contributions. ML Insights has the charts; the predictor shows per-class contributions."},
    {"keys": ["f1", "macro", "accuracy", "precision", "recall"], "a": "**Accuracy** = share correct. **Precision** = of phones predicted in a class, how many truly belong. **Recall** = of phones truly in a class, how many we caught. **Macro-F1** averages F1 across all six classes equally - the fairest number with unbalanced classes, which is why models are selected by macro-F1 on a **group split** (whole phone models held out)."},
    {"keys": ["confusion matrix"], "a": "A **confusion matrix** tabulates predicted vs actual class for every test phone - the diagonal is correct; off-diagonal cells show neighbouring bands mixing (expected between adjacent price bands)."},
    {"keys": ["overfit", "underfit", "generalis", "generaliz"], "a": "**Overfitting** = memorising training data; great train scores, weak test scores. Guards here: holding out entire phone models (**group split**), hyperparameter tuning, and comparing four algorithms before deployment."},
    {"keys": ["one hot", "one-hot", "encoding", "categorical"], "a": "**One-hot encoding** turns categorical features (display type, chipset maker, network) into 0/1 columns so linear models can use them."},
    {"keys": ["scaling", "standard scaler", "imputer", "preprocess"], "a": "The sklearn pipeline **imputes** missing values (median), **standard-scales** numeric features, then **one-hot encodes** categoricals. The exact fitted pipeline is exported and served by this API."},
    {"keys": ["how does the prediction work", "how does prediction work", "how does the model work", "prediction work"], "a": "The predictor takes **12 specification inputs** -> impute -> scale -> one-hot -> softmax classifier -> probability over **six price categories** -> predicted band + probabilities + SHAP contributions. It predicts a *category*, never a rupee amount - actual prices live in the catalogue's verified listings."},
    {"keys": ["price categor", "price class", "six class", "six categor"], "a": "The six price categories are:\n" + "\n".join(f"- {c}" for c in CLASS_LABELS) + "\nThey're project-defined bands generated programmatically from verified prices; the model outputs a band with probabilities."},
    {"keys": ["dataset", "trained on", "training data", "how many phone", "how many variant", "how many brand"], "a": None},  # filled dynamically
    {"keys": ["what if lab", "what-if", "whatif"], "a": "The **What-If Lab** reruns the trained model on a modified specification next to a baseline, showing how the predicted category moves and listing exactly which inputs changed."},
    {"keys": ["recommendation engine", "how do recommendations work", "smart recommendation"], "a": "**Smart Recommendations** filters the catalogue by your mandatory constraints (budget, RAM, storage, battery, display, 5G...), then scores every surviving phone against weighted preference dimensions (price fit, processor, RAM/storage, battery, display, camera, charging, connectivity). Weights are configurable in Settings."},
    {"keys": ["tech stack", "architecture", "built with", "what is this project", "about this project"], "a": "**SmartPrice AI** = Python (scikit-learn, pandas, SHAP) for training; **Flask** API; **MySQL** (SQLite in dev) with eight relational tables; **APScheduler** price-sync jobs; **React + Vite + Tailwind** frontend. The demo packs the real trained pipeline, catalogue and metrics into one offline HTML file."},
    {"keys": ["api", "endpoint"], "a": "The Flask API exposes: POST /api/predict (category + probabilities + SHAP), GET /api/phones, GET /api/phones/<id>, GET /api/prices/<variant>, POST /api/compare, GET /api/recommend, GET /api/ml/metrics, POST /api/assistant. Auth is session/role based."},
    {"keys": ["photosynthesis"], "a": "**Photosynthesis** is how plants turn light into chemical energy: chlorophyll captures sunlight and converts CO2 and water into glucose, releasing oxygen. It powers nearly every food chain on Earth."},
    {"keys": ["gravity"], "a": "**Gravity** is the attraction between anything with mass - Newton's force law or Einstein's curved spacetime. On Earth it accelerates objects at ~9.8 m/s2; it's also why dropping your phone is expensive."},
    {"keys": ["speed of light"], "a": "The **speed of light** in vacuum is exactly 299,792,458 m/s - the universal speed limit. Even light slows slightly inside glass or water."},
    {"keys": ["water", "h2o"], "a": "Pure **water** is H2O: two hydrogen atoms bonded to one oxygen. It boils at 100C and freezes at 0C at sea level, covering ~71% of Earth's surface."},
    {"keys": ["continent"], "a": "Earth has **seven continents**: Asia, Africa, North America, South America, Antarctica, Europe and Australia/Oceania. Asia is the largest by area and population."},
    {"keys": ["capital of india", "india capital"], "a": "The capital of India is **New Delhi** - seat of Parliament, the Supreme Court and Rashtrapati Bhavan."},
    {"keys": ["largest ocean", "pacific"], "a": "The **Pacific Ocean** is the largest and deepest ocean - over 63 million square miles, with the Mariana Trench (~11km) at its western edge."},
    {"keys": ["artificial intelligence", "what is ai"], "a": "**Artificial intelligence** is the field of building systems that perform tasks we associate with human intelligence. Machine learning is its dominant modern approach: learn patterns from data instead of hand-coding rules - exactly what this project's price classifier does."},
    {"keys": ["machine learning", "what is ml"], "a": "**Machine learning** fits models to data to predict or decide without explicit per-case programming. This project: curate data -> engineer features -> train several algorithms -> evaluate on held-out phones -> deploy the winner behind an API."},
    {"keys": ["python"], "a": "**Python** is a high-level language dominant in data science thanks to pandas, scikit-learn and PyTorch. This project uses it for training, evaluation and the Flask backend."},
    {"keys": ["react"], "a": "**React** builds UIs from components that re-render when state changes. This project's frontend is React 18 + Vite + Tailwind; the demo mirrors the same UI in plain HTML/JS."},
    {"keys": ["sql", "mysql", "database"], "a": "**SQL** databases store structured rows in relational tables. Production here is **MySQL** with eight tables (brands, smartphones, phone_variants, retailers, retailer_listings, price_history, users, prediction_history); local dev falls back to SQLite."},
    {"keys": ["prime minister", "president", "election", "stock price", "share price", "weather", "today news", "cricket score", "bitcoin price", "who won"], "a": "I work **fully offline** - no live news, market or weather data - so I avoid guessing at current affairs. Within this project I can answer anything about phones, prices, the model or the codebase."},
]

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
_catalogue_cache = None


def _catalogue() -> list[dict]:
    global _catalogue_cache
    if _catalogue_cache is None:
        rows = db.query_all(
            """SELECT v.variant_id, p.model_name, b.brand_name AS brand, v.ram_gb, v.storage_gb,
                      p.processor_name, p.processor_tier, p.battery_mah, p.primary_camera_mp,
                      p.selfie_camera_mp, p.display_type, p.refresh_rate_hz, p.brightness_nits,
                      p.charging_watts, p.network_type, p.dual_sim, best.price
               FROM phone_variants v
               JOIN smartphones p ON p.phone_id = v.phone_id
               JOIN brands b ON b.brand_id = p.brand_id
               LEFT JOIN (SELECT l.variant_id AS vid, lh.selling_price AS price
                          FROM retailer_listings l
                          JOIN price_history lh ON lh.listing_id = l.listing_id
                          WHERE lh.recorded_at = (SELECT MAX(recorded_at)
                                  FROM price_history WHERE listing_id = l.listing_id)
                         ) best ON best.vid = v.variant_id""")
        _catalogue_cache = [dict(r) for r in rows]
    return _catalogue_cache


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower().replace("&", " and ")).strip()


def _find_phones(text: str, limit: int = 3) -> list[dict]:
    strip = r"\b(tell me about|about|specs? of|details? of|price of|price|compare|vs|versus|and|with|the|review|should i buy|is|good|worth it|phone|variant|what is|whats|which|category|class|predict|buying|buy|of|for|to|in|mobile|smartphone|does|do|a|an)\b"
    q = _norm(re.sub(strip, " ", text)).split()
    tokens: list[str] = []
    for t in q:
        tokens.append(t)
        if t in BRAND_ALIASES:
            tokens.append(_norm(BRAND_ALIASES[t]))
    if not tokens:
        return []
    scored = []
    for p in _catalogue():
        norm = _norm(p["brand"] + " " + p["model_name"])
        n_tokens = norm.split()
        hit = sum(1 for t in tokens if any(n == t or (len(t) >= 4 and n.startswith(t)) for n in n_tokens))
        exact = 2 if norm in " ".join(tokens) else 0
        score = (hit + exact) / max(len(tokens), 1)
        if score >= 0.5:
            scored.append((score, p))
    scored.sort(key=lambda x: (-x[0], -x[1]["processor_tier"]))
    seen: dict[str, dict] = {}
    for score, p in scored:
        key = p["brand"] + " " + p["model_name"]
        if key not in seen or p["ram_gb"] > seen[key]["ram_gb"]:
            seen[key] = p
    return list(seen.values())[:limit]


def _find_phone(text: str) -> dict | None:
    hits = _find_phones(text, limit=1)
    return hits[0] if hits else None


def _parse_money(num: str, unit: str | None) -> int | None:
    try:
        v = float(num.replace(",", ""))
    except ValueError:
        return None
    v *= {"k": 1_000, "lakh": 100_000, "lac": 100_000, "l": 100_000,
          "cr": 10_000_000, "crore": 10_000_000}.get(unit or "", 1)
    return round(v)


def _parse_budget(q: str) -> int | None:
    m = re.search(r"(?:under|below|less than|upto|up to|at most|max|within|budget of|budget is|budget)\D{0,6}(?:rs\.?|₹|inr)?\s*([\d,.]+)\s*(k|lakh|lac|l|cr|crore)?\b", q)
    if m:
        return _parse_money(m.group(1), m.group(2))
    m = re.search(r"(?:rs\.?|₹)\s*([\d,.]+)\s*(k|lakh|lac|l|cr|crore)?\s*(?:budget|only)?\b", q)
    if m and re.search(r"\b(budget|under|below|around|about|near)\b", q):
        return _parse_money(m.group(1), m.group(2))
    m = re.search(r"([\d,.]+)\s*(k|lakh)\b", q)
    if m:
        return _parse_money(m.group(1), m.group(2))
    return None


def _parse_filters(q: str) -> dict:
    f: dict = {}
    m = re.search(r"(\d{1,2})\s*gb\s*ram", q) or re.search(r"ram\s*(?:of|is)?\s*(\d{1,2})\s*gb", q)
    if m:
        f["min_ram"] = int(m.group(1))
    if (m := re.search(r"(\d{2,3})\s*mp", q)):
        f["min_camera"] = int(m.group(1))
    if (m := re.search(r"(\d{4,5})\s*mah", q)):
        f["min_battery"] = int(m.group(1))
    if (m := re.search(r"(\d{1,3})\sw\b", q)):
        f["min_charging"] = int(m.group(1))
    if (m := re.search(r"(\d{2,3})\s*hz", q)):
        f["min_refresh"] = int(m.group(1))
    if (m := re.search(r"(\d{2,4})\s*gb\s*(?:storage|rom)", q)):
        f["min_storage"] = int(m.group(1))
    if re.search(r"\bamoled|oled\b", q):
        f["display_type"] = "AMOLED"
    if re.search(r"\bips\b", q):
        f["display_type"] = "IPS LCD"
    if re.search(r"\b5g\b", q):
        f["prefer_5g"] = True
    if (m := re.search(r"\btier\s*([1-8])\b", q)):
        f["preferred_tier"] = int(m.group(1))
    return f


def _value_score(p: dict) -> float:
    price = p["price"] or 1
    return (p["processor_tier"] * 100 + p["ram_gb"] * 4 + p["storage_gb"] / 10
            + p["battery_mah"] / 500 + p["charging_watts"] / 2) / price


def _fmt_inr(v) -> str:
    if v is None:
        return "price unavailable"
    return f"₹{int(round(v)):,}"


def _phone_title(p: dict) -> str:
    return f"**{p['brand']} {p['model_name']}** ({p['ram_gb']}GB/{p['storage_gb']}GB)"


def _phone_card(p: dict, with_category: bool = False) -> str:
    out = (f"{_phone_title(p)} - **{_fmt_inr(p['price'])}**\n"
           f"- {p['processor_name']} - tier {p['processor_tier']}/8 ({TIER_NOTES.get(p['processor_tier'], '')})\n"
           f"- {p['battery_mah']}mAh battery, {p['charging_watts']}W charging\n"
           f"- {p['display_type']} {p['refresh_rate_hz']}Hz, up to {p['brightness_nits'] or '—'} nits\n"
           f"- {p['primary_camera_mp']:g}MP main / {p['selfie_camera_mp']:g}MP selfie, {p['network_type']}"
           + (", dual SIM" if p["dual_sim"] else ""))
    if with_category:
        try:
            from services.prediction_service import get_prediction_service
            svc = get_prediction_service()
            spec = {k: p[k] for k in ("ram_gb", "storage_gb", "battery_mah", "primary_camera_mp",
                                      "selfie_camera_mp", "processor_name", "processor_tier",
                                      "display_type", "network_type", "brightness_nits",
                                      "charging_watts", "refresh_rate_hz")}
            spec["dual_sim"] = bool(p["dual_sim"])
            res = svc.predict(spec, save=False)
            if res.get("ok"):
                probs = res["probabilities"]
                top2 = sorted(probs.items(), key=lambda kv: -kv[1])[:2]
                top_s = ", ".join(f"{k} {v * 100:.1f}%" for k, v in top2)
                out += (f"\n- the trained model places this spec sheet in "
                        f"**{res['predicted_category']}** ({top_s})")
        except Exception:
            pass
    return out


def _ranked_list(pool: list[dict], key_fn, n: int = 3) -> str:
    return "\n".join(f"- {_phone_title(p)} - {_fmt_inr(p['price'])} ({key_fn(p)})" for p in pool[:n])


def _best_under(budget: int, filters: dict, use_case: str | None, n: int = 6) -> list[dict]:
    pool = [p for p in _catalogue() if p["price"] is not None and p["price"] <= budget]
    if filters.get("min_ram"):
        pool = [p for p in pool if p["ram_gb"] >= filters["min_ram"]]
    if filters.get("min_camera"):
        pool = [p for p in pool if p["primary_camera_mp"] >= filters["min_camera"]]
    if filters.get("min_battery"):
        pool = [p for p in pool if p["battery_mah"] >= filters["min_battery"]]
    if filters.get("min_charging"):
        pool = [p for p in pool if p["charging_watts"] >= filters["min_charging"]]
    if filters.get("min_storage"):
        pool = [p for p in pool if p["storage_gb"] >= filters["min_storage"]]
    if filters.get("min_refresh"):
        pool = [p for p in pool if p["refresh_rate_hz"] >= filters["min_refresh"]]
    if filters.get("display_type"):
        pool = [p for p in pool if p["display_type"] == filters["display_type"]]
    if filters.get("preferred_tier"):
        t = [p for p in pool if p["processor_tier"] >= filters["preferred_tier"]]
        if t:
            pool = t
    if filters.get("prefer_5g"):
        g5 = [p for p in pool if p["network_type"] == "5G"]
        if g5:
            pool = g5
    sorters = {
        "gaming": lambda p: (-p["processor_tier"], -p["refresh_rate_hz"], -p["charging_watts"]),
        "camera": lambda p: (-p["primary_camera_mp"], -p["processor_tier"]),
        "battery": lambda p: (-p["battery_mah"], -p["charging_watts"]),
        "media": lambda p: (0 if p["display_type"] in ("AMOLED", "OLED") else 1, -(p["brightness_nits"] or 0), -p["refresh_rate_hz"]),
    }
    if use_case in sorters:
        pool.sort(key=sorters[use_case])
    else:
        pool.sort(key=lambda p: -_value_score(p))
    return pool[:n]


def _compare(a: dict, b: dict) -> str:
    rows = [("Price", lambda p: _fmt_inr(p["price"])),
            ("RAM / storage", lambda p: f"{p['ram_gb']}/{p['storage_gb']} GB"),
            ("Processor", lambda p: f"{p['processor_name']} (tier {p['processor_tier']})"),
            ("Battery", lambda p: f"{p['battery_mah']}mAh, {p['charging_watts']}W"),
            ("Display", lambda p: f"{p['display_type']} {p['refresh_rate_hz']}Hz"),
            ("Cameras", lambda p: f"{p['primary_camera_mp']:g}MP main / {p['selfie_camera_mp']:g}MP selfie"),
            ("Network", lambda p: p["network_type"] + (", dual SIM" if p["dual_sim"] else ""))]
    out = f"**{a['brand']} {a['model_name']}** vs **{b['brand']} {b['model_name']}**\n\n"
    for label, fn in rows:
        out += f"- {label}: {fn(a)} - {fn(b)}\n"
    value_p = a if _value_score(a) >= _value_score(b) else b
    power_p = a if a["processor_tier"] >= b["processor_tier"] else b
    cam_p = a if a["primary_camera_mp"] >= b["primary_camera_mp"] else b
    bat_p = a if a["battery_mah"] >= b["battery_mah"] else b
    out += (f"\n**Verdict** - best spec-per-rupee: {_phone_title(value_p)}. "
            f"Stronger performance: {power_p['brand']} {power_p['model_name']} (tier {power_p['processor_tier']}). "
            f"Better camera: {cam_p['brand']} {cam_p['model_name']} ({cam_p['primary_camera_mp']:g}MP). "
            f"Bigger battery: {bat_p['brand']} {bat_p['model_name']} ({bat_p['battery_mah']}mAh).")
    return out


def _worth_it(p: dict) -> str:
    price = p["price"] or 0
    peers = [x for x in _catalogue() if x["price"] is not None and x["variant_id"] != p["variant_id"]
             and abs(x["price"] - price) <= price * 0.2]
    avg_tier = sum(x["processor_tier"] for x in peers) / len(peers) if peers else p["processor_tier"]
    pros, cons = [], []
    if p["processor_tier"] >= avg_tier + 1:
        pros.append(f"chipset is a class above similarly-priced phones (tier {p['processor_tier']} vs ~{avg_tier:.1f} average)")
    if p["battery_mah"] >= 5500:
        pros.append(f"{p['battery_mah']}mAh battery is above the mainstream 5000mAh standard")
    if p["charging_watts"] >= 67:
        pros.append(f"{p['charging_watts']}W charging refills quickly")
    if p["display_type"] in ("AMOLED", "OLED"):
        pros.append(f"{p['display_type']} panel at {p['refresh_rate_hz']}Hz")
    if p["ram_gb"] >= 12:
        pros.append(f"{p['ram_gb']}GB RAM is future-proof")
    if p["processor_tier"] < avg_tier - 1:
        cons.append(f"chipset is a class below similarly-priced rivals (tier {p['processor_tier']} vs ~{avg_tier:.1f} average)")
    if p["charging_watts"] <= 18:
        cons.append(f"{p['charging_watts']}W charging is slow by current standards")
    if p["refresh_rate_hz"] <= 60:
        cons.append("60Hz refresh rate feels dated next to 120Hz rivals")
    if price > 40000 and p["network_type"] != "5G":
        cons.append("no 5G despite a premium price")
    verdict = ("a solid buy" if len(pros) >= len(cons) + 1
               else "a reasonable buy with trade-offs" if len(pros) > len(cons)
               else "hard to recommend at this price unless the deal is good")
    pro_s = "\n".join("- " + x for x in pros) or "- balanced, dependable spec sheet with no glaring weakness"
    con_s = "\n".join("- " + x for x in cons) or "- nothing significant - the spec sheet matches its price class"
    return (f"**Should you buy the {p['brand']} {p['model_name']}?** - {verdict} at **{_fmt_inr(price)}**.\n\n"
            f"**For**\n{pro_s}\n\n**Against**\n{con_s}\n\n"
            f"Compare it with rivals: *\"compare {p['model_name']} with ...\"* - or check the What-If Lab.")


# ---------------------------------------------------------------------------
# safe math + units
# ---------------------------------------------------------------------------
def _safe_math(expr: str):
    e = (expr.lower().replace(",", "").replace("×", "*").replace("✕", "*")
         .replace("÷", "/").replace("^", "**").replace("√", "math.sqrt"))
    e = re.sub(r"\bsqrt\s*\(", "math.sqrt(", e)
    e = re.sub(r"\bpi\b", "math.pi", e)
    bare = e.replace("math.sqrt", "").replace("math.pi", "")
    if not re.fullmatch(r"[\d\s+\-*/().%]*", bare) or re.search(r"[a-z]", bare) or not re.search(r"\d", e):
        return None
    node = None
    try:
        node = ast.parse(e, mode="eval")
    except (SyntaxError, ValueError):
        return None
    allowed = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Load,
               ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow,
               ast.USub, ast.UAdd, ast.Call, ast.Attribute, ast.Name)
    for n in ast.walk(node):
        if not isinstance(n, allowed):
            return None
        if isinstance(n, ast.Call) and getattr(n.func, "attr", None) not in ("sqrt",):
            return None
        if isinstance(n, ast.Name) and n.id not in ("math",):
            return None
        if isinstance(n, ast.Constant) and not isinstance(n.value, (int, float)):
            return None
    try:
        v = eval(compile(node, "<math>", "eval"))
        return v if isinstance(v, (int, float)) and math.isfinite(v) else None
    except Exception:
        return None


def _math_units_answer(q: str) -> str | None:
    s = q.lower().strip().rstrip("?").strip()
    m = re.search(r"([\d.]+)\s*%\s*of\s*([\d,.]+)", s)
    if m:
        v = float(m.group(1)) / 100 * float(m.group(2).replace(",", ""))
        extra = f" ({_fmt_inr(v)})" if float(m.group(2).replace(",", "")) >= 1000 else ""
        return f"**{m.group(1)}% of {m.group(2)}** = **{round(v * 100) / 100}**{extra}"
    m = re.search(r"([\d.]+)\s*%\s*(?:off|discount)\s*(?:on|of|from)?\s*([\d,.]+)", s)
    if m:
        b = float(m.group(2).replace(",", ""))
        v = b * (1 - float(m.group(1)) / 100)
        extra = f" - {_fmt_inr(v)}" if b >= 1000 else ""
        return f"**{m.group(1)}% off {m.group(2)}** = **{round(v * 100) / 100}** (you save {round(b - v, 2)}){extra}"
    m = re.search(r"sum of (?:all )?(?:numbers |integers )?1 to (\d+)", s)
    if m:
        n = int(m.group(1))
        return f"**Sum of 1 to {n}** = {n}*({n}+1)/2 = **{n * (n + 1) // 2}**"
    m = re.search(r"average of ([\d.,\s]+)$", s)
    if m:
        nums = [float(x) for x in re.split(r"[,\s]+", m.group(1).strip()) if x]
        if len(nums) > 1:
            return f"**Average of {', '.join(str(x) for x in nums)}** = **{round(sum(nums) / len(nums), 2)}**"
    m = re.search(r"([\d.]+)\s*mah\s*(?:to|in|=)\s*wh", s)
    if m:
        return f"**{m.group(1)}mAh** ~ **{float(m.group(1)) / 1000 * 3.85:.2f} Wh** (cell energy at the industry-typical 3.85V nominal voltage)."
    m = re.search(r"([\d.]+)\s*wh\s*(?:to|in|=)\s*mah", s)
    if m:
        return f"**{m.group(1)}Wh** ~ **{round(float(m.group(1)) / 3.85 * 1000)} mAh** (at 3.85V nominal)."
    m = re.search(r"([\d.]+)\s*gb\s*(?:to|in|=)\s*mb", s)
    if m:
        return f"**{m.group(1)} GB** = **{float(m.group(1)) * 1024:,.0f} MB** (binary; storage makers often count 1GB = 1000MB)."
    m = re.search(r"([\d.]+)\s*(?:inch|inches)\s*(?:to|in|=)\s*cm", s)
    if m:
        return f"**{m.group(1)} inches** = **{float(m.group(1)) * 2.54:.2f} cm**."
    m = re.search(r"([\d.]+)\s*cm\s*(?:to|in|=)\s*inch", s)
    if m:
        return f"**{m.group(1)} cm** = **{float(m.group(1)) / 2.54:.2f} inches**."
    m = re.search(r"(-?[\d.]+)\s*(?:degree\s*)?c(?:elsius)?\s*(?:to|in|=)\s*f", s)
    if m:
        return f"**{m.group(1)}C** = **{float(m.group(1)) * 9 / 5 + 32:.1f}F**."
    m = re.search(r"(-?[\d.]+)\s*(?:degree\s*)?f(?:ahrenheit)?\s*(?:to|in|=)\s*c", s)
    if m:
        return f"**{m.group(1)}F** = **{(float(m.group(1)) - 32) * 5 / 9:.1f}C**."
    m = re.search(r"([\d.]+)\s*(?:lakh|lac)\s*(?:to|in|=)\s*million", s)
    if m:
        return f"**{m.group(1)} lakh** = **{float(m.group(1)) / 10} million**."
    m = re.search(r"([\d.]+)\s*(?:crore|cr)\s*(?:to|in|=)\s*million", s)
    if m:
        return f"**{m.group(1)} crore** = **{float(m.group(1)) * 10} million**."
    cleaned = re.sub(r"^(what\s+is|whats|what's|calculate|compute|solve|evaluate|how much is)\s*", "", s).rstrip("= ").strip()
    if re.fullmatch(r"[\d\s+\-*/().,^%√x×÷]+", cleaned) and re.search(r"\d", cleaned) and re.search(r"[+\-*/^%×÷]", cleaned):
        v = _safe_math(cleaned)
        if v is not None:
            return f"**{cleaned}** = **{round(v * 1e6) / 1e6}**"
    return None


# ---------------------------------------------------------------------------
# per-session conversation memory
# ---------------------------------------------------------------------------
_SESSIONS: dict[str, dict] = {}

JokeState = {"idx": 0}


def _session(sid: str) -> dict:
    return _SESSIONS.setdefault(sid or "anon", {})


def _metrics_answer() -> str:
    import json as _json
    import os
    import config as cfg
    if not os.path.exists(cfg.METRICS_PATH):
        return "Metrics will appear after training (ml/train.py)."
    with open(cfg.METRICS_PATH, encoding="utf-8") as f:
        M = _json.load(f)
    sel = M["selected_model"]
    r = M["results"][sel]
    others = sorted(((k, v) for k, v in M["results"].items() if k != sel),
                    key=lambda kv: -kv[1]["f1_macro"])
    other_s = "\n".join(f"- {k}: accuracy {v['accuracy'] * 100:.1f}%, macro-F1 {v['f1_macro'] * 100:.1f}%"
                        for k, v in others)
    return (f"**Deployed model: {sel}** - accuracy **{r['accuracy'] * 100:.1f}%**, macro-F1 "
            f"**{r['f1_macro'] * 100:.1f}%** on the held-out group split (whole phone models unseen "
            f"during training). Measured, not estimated.\n\nThe other trained algorithms:\n{other_s}\n\n"
            f"Full curves and confusion matrices are in ML Insights and the project report.")


def _capabilities() -> str:
    return ("I'm a fully offline assistant, but inside this project I can do a lot:\n\n"
            "**Shopping help**\n- \"best gaming phone under 30000\" / \"best camera phone under 25000\" / \"cheapest 5G phone\" / \"top 5 phones\" / \"show Samsung phones\"\n\n"
            "**Phone intel**\n- \"specs of iPhone 16\" / \"price of Galaxy S24\" / \"compare iPhone 16 and Galaxy S24\" / \"should I buy Pixel 8\" / \"phones like Redmi Note 13\"\n\n"
            "**Model insights**\n- \"which category is Redmi Note 13?\" (I run the real trained model) / \"explain my prediction\" / \"how accurate is the model?\" / \"what is SHAP?\"\n\n"
            "**Everyday**\n- math: \"124*87+4500\", \"15% of 24000\", \"20% off on 35000\", \"sum of 1 to 100\"\n"
            "- units: \"5000 mAh to Wh\", \"6 inch to cm\", \"1 crore to million\" / date & time / coin flip / dice\n\n"
            "**Knowledge** - display tech, chipsets, ML concepts, this project's architecture. Try anything!")


# ---------------------------------------------------------------------------
# main entry point
# ---------------------------------------------------------------------------
def answer(question: str, session_id: str = "anon") -> dict:
    q = re.sub(r"\s+", " ", (question or "").lower().strip())
    mem = _session(session_id)
    budget = _parse_budget(q)
    filters = _parse_filters(q)

    def respond(text: str, suggestions=None, data=None) -> dict:
        return {"answer": text, "suggestions": suggestions or [], "data": data or {}}

    if not q:
        return respond('Ask me anything - *"help"* lists my skills.')

    # greetings / identity / small talk
    if re.match(r"^(hi+|hello+|hey+|namaste|yo|good (morning|afternoon|evening))\b", q):
        return respond("Hello! I can help you pick a phone, compare models, explain specs, run the trained price model on any configuration, or do quick math. What would you like to know?",
                       ["Best phone under 20000", "Compare iPhone 16 and Galaxy S24", "What is SHAP?"])
    if re.search(r"(who are you|your name|are you (chatgpt|gpt|a bot|an ai|real|human|llm)|who (made|created|built|trained) you|which (ai|model|llm) (are|powers) you)", q):
        n_models = len({p["brand"] + " " + p["model_name"] for p in _catalogue()})
        return respond(f"I'm the **SmartPrice AI assistant** - a local NLU engine built into this project's Flask backend. I'm connected to the **real trained model** (I run actual predictions on any spec sheet), the **real catalogue** ({len(_catalogue())} variants, {n_models} models) and the project's documentation. I'm not ChatGPT and I don't use the internet - no hallucinated specs: every phone fact comes from the dataset and every category claim comes from the actual model. Say **help** to see everything I can do.")
    if re.search(r"(^help\b|what can you do|what can i ask|capabilit|how do you work|full menu)", q):
        return respond(_capabilities())
    if re.match(r"^(thanks|thank you|thx|ty|great|awesome|nice|cool|perfect)\b", q):
        return respond("You're welcome! Anything else - comparisons, budgets, model insights?")
    if re.match(r"^(bye|goodbye|see ya|good night)\b", q):
        return respond("Goodbye! Happy phone hunting - I'm here whenever you need a spec checked.")
    if re.search(r"(joke|make me laugh|something funny)", q):
        JokeState["idx"] = (JokeState["idx"] + 1) % len(JOKES)
        return respond(JOKES[JokeState["idx"] - 1] + "\n\nWant another? Just ask.")
    if re.search(r"flip.*coin", q):
        return respond(f"The coin landed: **{'Heads' if __import__('random').random() < 0.5 else 'Tails'}**.")
    if re.search(r"roll.*(dice|die)\b", q):
        import random
        return respond(f"You rolled: **{random.randint(1, 6)}**.")
    if re.search(r"random number", q):
        import random
        m = re.search(r"between\s*(-?\d+)\s*(?:and|to)\s*(-?\d+)", q)
        lo, hi = (int(m.group(1)), int(m.group(2))) if m else (1, 100)
        return respond(f"**{random.randint(lo, hi)}** (between {lo} and {hi}).")
    if re.search(r"(what.*date|date today|today'?s date|current date|what time|time now|what day is)", q):
        from datetime import datetime
        return respond(f"It's **{datetime.now().strftime('%A, %d %B %Y, %I:%M %p')}** (server clock).")

    # math & units
    mu = _math_units_answer(q)
    if mu:
        return respond(mu)

    # follow-ups
    if re.match(r"^(more|next|others?|more options|show more|anything else|what else)\b", q):
        lst = mem.get("last_list") or []
        if len(lst) > 3:
            more = lst[3:6]
            mem["last_list"] = lst[:3] + lst[6:]
            return respond("**More options** from your last query:\n" + _ranked_list(more, lambda p: f"tier {p['processor_tier']}, {p['ram_gb']}/{p['storage_gb']}"))
        if mem.get("last_phone"):
            return respond(f"Tell me a rival and I'll run the comparison - e.g. \"compare {mem['last_phone']['model_name']} with Galaxy S24\".")
        return respond("More of what? Ask for a shortlist first - e.g. \"best phone under 20000\" - then say **more**.")
    if re.search(r"(compare (it|them|both|these)|it vs |them vs )", q) and mem.get("last_phone"):
        rival = _find_phone(q)
        if rival and rival["variant_id"] != mem["last_phone"]["variant_id"]:
            mem["last_rival"] = rival
            return respond(_compare(mem["last_phone"], rival))
        return respond(f"Which rival should I bring in against the **{mem['last_phone']['brand']} {mem['last_phone']['model_name']}**? Name any phone from the catalogue.")
    if re.match(r"^(why|how come)", q) and mem.get("last_list"):
        p = mem["last_list"][0]
        return respond(f"Why **{p['brand']} {p['model_name']}** topped the list: it pairs tier **{p['processor_tier']}** performance ({p['processor_name']}) with {p['ram_gb']}GB/{p['storage_gb']}GB, a {p['battery_mah']}mAh battery and {p['display_type']} {p['refresh_rate_hz']}Hz at **{_fmt_inr(p['price'])}** - the best spec-per-rupee ratio of the matches.")

    # compare X and Y
    parts = re.split(r"\s+(?:vs\.?|versus|with|and|or)\s+", q)
    if re.search(r"compare|difference between|\bvs\.?\b|versus", q) and len(parts) >= 2:
        a, b = _find_phone(parts[0]), _find_phone(parts[1])
        if a and b and a["variant_id"] != b["variant_id"]:
            mem["last_phone"], mem["last_rival"] = a, b
            return respond(_compare(a, b))
        have = a or b
        if have:
            miss = parts[1] if a else parts[0]
            near = _find_phones(miss, limit=2)
            hint = " - did you mean " + " or ".join(f"{x['brand']} {x['model_name']}" for x in near) + "?" if near else " - it may not be in this catalogue."
            return respond(f"I found **{have['brand']} {have['model_name']}** but couldn't match \"{miss}\"{hint}")

    # category prediction (runs the real trained pipeline)
    m = (re.search(r"(?:which|what)\s+(?:price\s+)?(?:category|class|band)\s+(?:is|does|for|of|would)?\s*(?:the\s*)?(.+?)\??$", q)
         or re.search(r"(?:category|class)\s+of\s+(.+?)\??$", q)
         or re.search(r"predict\s+(?:the\s+)?(?:price\s+)?(?:category|class|band)?\s*(?:of|for)\s*(.+?)\??$", q))
    if m:
        frag = m.group(1)
        p = _find_phone(frag)
        if p:
            mem["last_phone"] = p
            return respond(f"Running the **real trained model** on the {p['brand']} {p['model_name']}'s spec sheet:\n\n"
                           f"{_phone_card(p, with_category=True)}\n\n"
                           "Note the difference between the model's *category estimate* (from specs alone) and the **verified market price** above - that gap is exactly what makes this a prediction, not a lookup.",
                           [f"Compare {p['model_name']} with a rival", "How accurate is the model?"])
        if not re.search(r"\b(amoled|ram|battery|storage|processor|refresh|5g|shap|model|accuracy|dataset|class)\b", frag):
            near = _find_phones(frag, limit=2)
            if near:
                return respond(f"Did you mean {' or '.join('**' + x['brand'] + ' ' + x['model_name'] + '**' for x in near)}? Ask \"which category is {near[0]['model_name']}?\".")
            return respond(f"I couldn't match \"{frag}\" to a catalogue phone. I can still explain how categories work - ask \"what are the price categories?\".")

    # worth it / should I buy
    m = (re.search(r"should i (?:buy|get|purchase)\s+(.+?)\??$", q)
         or re.search(r"is\s+(.+?)\s+(?:good|worth (?:it|buying)|any good|reliable|durable)\??$", q)
         or re.search(r"(.+?)\s+(?:review|worth it|opinion)\??$", q))
    if m:
        p = _find_phone(m.group(1))
        if p:
            mem["last_phone"] = p
            return respond(_worth_it(p))

    # alternatives
    m = re.search(r"(?:alternatives? to|similar to|phones? like|other (?:options?|phones?) like)\s+(.+?)\??$", q)
    if m:
        p = _find_phone(m.group(1))
        if p:
            price = p["price"] or 0
            alts = sorted([x for x in _catalogue() if x["price"] is not None and x["variant_id"] != p["variant_id"]
                           and abs(x["price"] - price) <= price * 0.15],
                          key=lambda x: -_value_score(x))[:3]
            mem["last_phone"] = p
            if alts:
                return respond(f"**Alternatives to the {p['brand']} {p['model_name']}** ({_fmt_inr(price)}), priced within ±15% and ranked by spec-per-rupee:\n"
                               + _ranked_list(alts, lambda x: f"tier {x['processor_tier']}, {x['ram_gb']}/{x['storage_gb']}")
                               + f"\n\nSay \"compare {p['model_name']} with {alts[0]['model_name']}\" for a head-to-head.")
            return respond("It's quite alone in its price band - try widening the budget.")

    # price of a phone
    m = re.search(r"(?:price of|how much (?:is|does)|cost of|what does)\s+(.+?)\??(?:cost)?$", q) or re.search(r"(.+?)\s+(?:price|cost)\b", q)
    if m:
        p = _find_phone(m.group(1))
        if p:
            mem["last_phone"] = p
            return respond(f"{_phone_card(p)}\n\nThis is the **latest verified compiled price** from the catalogue's retailer listings, not a guess. For the model's opinion on that spec sheet, ask \"which category is {p['model_name']}?\".")

    # specs of a phone
    m = re.search(r"(?:tell me about|about|specs?(?: of)?|details? (?:of|for)|what is|what's)\s+(.+?)\??$", q) or re.search(r"(.+?)\s+(?:specs?|details?|features)\b", q)
    if m:
        frag = m.group(1)
        frag_tokens = _norm(frag).split()
        brand_only = len(frag_tokens) <= 2 and all(
            any(x in _norm(b).split() or _norm(b) == x for b in {p["brand"] for p in _catalogue()}) or x in BRAND_ALIASES
            for x in frag_tokens)
        if not brand_only:
            p = _find_phone(frag)
            if p:
                mem["last_phone"] = p
                return respond(f"{_phone_card(p, with_category=True)}\n\nAsk \"price of {p['model_name']}\", \"should I buy {p['model_name']}?\" or \"compare {p['model_name']} with ...\" to go deeper.")

    # shopping: brand listing, budget + use-case
    use_case = ("gaming" if re.search(r"gaming|game|bgmi|cod|pubg|esports", q) else
                "camera" if re.search(r"camera|photo|photograph|vlog|selfie", q) else
                "battery" if re.search(r"battery|backup|endurance", q) else
                "media" if re.search(r"media|movie|netflix|multimedia", q) else None)
    brands_available = {p["brand"] for p in _catalogue()}
    brand_in_query = None
    for token in _norm(q).split():
        if token in BRAND_ALIASES:
            brand_in_query = BRAND_ALIASES[token]
            break
        for b in brands_available:
            if token == _norm(b):
                brand_in_query = b
                break
    wants_list = re.search(r"(best|top|suggest|recommend|good|buy|looking for|need|want|show|list|which phone|any phone|shortlist|cheapest|value)", q)

    if brand_in_query and wants_list:
        b_name = brand_in_query if brand_in_query in brands_available else None
        if not b_name:
            cand = [b for b in brands_available if brand_in_query.lower() in b.lower()]
            b_name = cand[0] if cand else brand_in_query
        pool = [p for p in _catalogue() if p["brand"] == b_name and p["price"] is not None]
        if budget is not None:
            pool = [p for p in pool if p["price"] <= budget]
        pool = sorted(pool, key=lambda p: -_value_score(p))[:5]
        mem["last_budget"], mem["last_list"] = budget, pool
        if not pool:
            return respond(f"No **{b_name}** phones {'under ' + _fmt_inr(budget) + ' ' if budget else ''}in the catalogue. Brands available: {', '.join(sorted(brands_available))}.")
        return respond(f"**{b_name} phones{' under ' + _fmt_inr(budget) if budget else ''}, best spec-per-rupee first:**\n"
                       + _ranked_list(pool, lambda p: f"tier {p['processor_tier']}, {p['ram_gb']}/{p['storage_gb']}")
                       + '\n\nSay **"more"** for the next batch, or "compare two of them".')

    if wants_list and (budget is not None or re.search(r"cheapest|value for money|best value", q)):
        f = dict(filters)
        if use_case:
            f["use_case"] = use_case
        eff_budget = budget if budget is not None else mem.get("last_budget")
        if re.search(r"cheapest", q) and budget is None:
            cheapest = sorted([p for p in _catalogue() if p["price"] is not None], key=lambda p: p["price"])[:3]
            mem["last_list"], mem["last_topic"] = cheapest, "recs"
            return respond("**Cheapest phones in the catalogue:**\n"
                           + _ranked_list(cheapest, lambda p: f"tier {p['processor_tier']}, {p['ram_gb']}/{p['storage_gb']}")
                           + '\n\nWant them filtered by specs? Try "cheapest 5G phone with AMOLED".')
        if eff_budget is not None:
            picks = _best_under(eff_budget, f, use_case)
            mem["last_budget"], mem["last_list"] = eff_budget, picks
            if not picks:
                cheapest = min([p for p in _catalogue() if p["price"] is not None], key=lambda p: p["price"])
                return respond(f"Nothing in the catalogue is under ₹{eff_budget:,} with those filters. The most affordable phone right now is {_phone_card(cheapest)}. Try a slightly higher budget.")
            f_desc = (" (filters: " + ", ".join(k.replace("_", " ") + " " + str(v) for k, v in filters.items()) + ")" if filters else "")
            label = use_case or "all-round value"
            return respond(f"**Top {min(len(picks), 3)} pick{'s' if len(picks) > 1 else ''} under ₹{eff_budget:,}** for {label}{f_desc}, ranked by spec-per-rupee:\n"
                           + _ranked_list(picks[:3], lambda p: f"tier {p['processor_tier']}, {p['ram_gb']}/{p['storage_gb']}")
                           + '\n\nSay **"more"** for the next options, or open Smart Recommendations to tune weights and mandatory filters.')

    if re.search(r"(top|best)\s*(5|five|3|three)?\s*phones?\b", q) and budget is None and not use_case:
        pool = sorted([p for p in _catalogue() if p["price"] is not None], key=lambda p: -_value_score(p))[:5]
        mem["last_list"], mem["last_topic"] = pool, "recs"
        return respond("**Top 5 by spec-per-rupee** (whole catalogue):\n"
                       + _ranked_list(pool, lambda p: f"tier {p['processor_tier']}, {p['ram_gb']}/{p['storage_gb']}")
                       + '\n\nAdd a budget or use-case and I\'ll rerank - "best gaming phone under 30000".')

    if re.search(r"(flagship|premium|most expensive|expensive)", q) and wants_list:
        pool = sorted([p for p in _catalogue() if p["price"] is not None], key=lambda p: -p["price"])[:3]
        mem["last_list"], mem["last_topic"] = pool, "recs"
        return respond("**The catalogue's flagships:**\n"
                       + _ranked_list(pool, lambda p: f"tier {p['processor_tier']}"))

    if re.search(r"what should i (buy|get)|which phone should|suggest me a phone|recommend me", q):
        if budget is not None:
            picks = _best_under(budget, filters, use_case)
            mem["last_budget"], mem["last_list"] = budget, picks
            if picks:
                return respond(f"**Top picks under ₹{budget:,}:**\n" + _ranked_list(picks, lambda p: f"tier {p['processor_tier']}, {p['ram_gb']}/{p['storage_gb']}"))
        return respond('Tell me your **budget** (and anything mandatory - 5G, AMOLED, big battery) and I\'ll shortlist from the catalogue. Examples: "best phone under 20000 with AMOLED", "best gaming phone under 30000". Budgets like "20k" or "1.5 lakh" work too.')

    # prediction context / metrics
    if re.search(r"(explain|walk me through).*(prediction|result)|why was my|what drove my", q):
        return respond("Open the AI Price Predictor, enter the twelve specification inputs, and the trained model returns a price CATEGORY with class probabilities and SHAP-based reasoning. After you run one, ask me again and I'll walk you through the contributions - the What-If Lab shows how each spec change moves the band.")
    if re.search(r"(accura|f1|how (good|well) is the model|model quality|is the model good)", q):
        return respond(_metrics_answer())

    # knowledge base
    best, best_score = None, 0
    for entry in KB:
        sc = 0
        for k in entry["keys"]:
            if k in q:
                sc += 2 if len(k) > 4 else 1
        if sc > best_score:
            best_score, best = sc, entry
    if best and best_score >= 1:
        text = best["a"]
        if text is None:  # dynamic dataset entry
            n_variants = len(_catalogue())
            n_models = len({p["brand"] + " " + p["model_name"] for p in _catalogue()})
            n_brands = len({p["brand"] for p in _catalogue()})
            text = (f"The model was trained on a **curated Indian-market dataset**: {n_variants} phone variants "
                    f"across {n_brands} brands ({n_models} distinct models), with 12 specification features and "
                    "six price classes. Training used a **group split by phone model** so evaluation measures "
                    "performance on genuinely unseen phones.")
        return respond(text)

    # fuzzy rescue
    near = _find_phones(q, limit=2)
    if near:
        p = near[0]
        return respond(f"I think you're asking about the {_phone_card(p, with_category=True)}\n\n"
                       f"If you meant something else - try \"specs of {p['model_name']}\", \"compare {p['model_name']} with ...\", or say **help** for the full menu.")

    # fallback
    return respond("I couldn't confidently match that - I'm an offline assistant, so I'm strongest **inside this project's world**:\n"
                   "- Shopping: \"best gaming phone under 30000\", \"cheapest 5G phone\", \"top 5 phones\"\n"
                   "- Phones: \"compare iPhone 16 and Galaxy S24\", \"should I buy Pixel 8?\"\n"
                   "- Model: \"which category is Redmi Note 13?\", \"what is SHAP?\", \"how accurate is the model?\"\n"
                   "- Everyday: math (\"15% of 24000\"), units (\"5000 mAh to Wh\"), date/time\n"
                   "If it's a general web question, I'll honestly tell you when I'm out of my depth rather than invent an answer.")
