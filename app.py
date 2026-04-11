from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import requests
import os
from datetime import datetime, date
import logging
import os


# ── Config ──────────────────────────────────────────
API_KEY = os.environ.get("DATAGOV_API_KEY", "579b464db66ec23bdd000001cdd3946e44ce4aad7209ff7b23ac571b")

AGMARKNET_URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"

COMMODITIES = [
    "Rice", "Wheat", "Maize", "Bajra", "Jowar",
    "Tomato", "Onion", "Potato", "Brinjal", "Cabbage",
    "Groundnut", "Soyabean", "Sunflower", "Cotton",
    "Turmeric", "Chilli", "Coriander",
    "Mango", "Banana", "Papaya",
    "Moong", "Arhar (Tur)", "Gram", "Sugarcane",
]

AUTO_REFRESH_SECONDS = 300

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("fawp")

app = Flask(__name__)
CORS(app)

# ── Category & emoji helpers ─────────────────────────
CATEGORY_MAP = {
    "grains":     ["Rice","Wheat","Maize","Bajra","Jowar","Sugarcane"],
    "vegetables": ["Tomato","Onion","Potato","Brinjal","Cabbage"],
    "oilseeds":   ["Groundnut","Soyabean","Sunflower","Cotton"],
    "spices":     ["Turmeric","Chilli","Coriander"],
    "fruits":     ["Mango","Banana","Papaya"],
    "pulses":     ["Moong","Arhar (Tur)","Gram"],
}
EMOJI_MAP = {
    "Rice":"🌾","Wheat":"🌾","Maize":"🌽","Bajra":"🌾","Jowar":"🌾",
    "Tomato":"🍅","Onion":"🧅","Potato":"🥔","Brinjal":"🍆","Cabbage":"🥦",
    "Groundnut":"🥜","Soyabean":"🫘","Sunflower":"🌻","Cotton":"🌿",
    "Turmeric":"🟡","Chilli":"🌶️","Coriander":"🌿",
    "Mango":"🥭","Banana":"🍌","Papaya":"🍈",
    "Moong":"🫘","Arhar (Tur)":"🫘","Gram":"🫘","Sugarcane":"🎋",
}

@app.template_global()
def commodity_category(name):
    for cat, items in CATEGORY_MAP.items():
        if name in items:
            return cat
    return "other"

@app.template_global()
def commodity_emoji(name):
    return EMOJI_MAP.get(name, "📦")


# ── Fetch from Agmarknet ─────────────────────────────
def fetch_commodity_prices(commodity, limit=5):
    params = {
        "api-key": API_KEY,
        "format": "json",
        "limit": limit,
        "filters[commodity]": commodity,
    }
    try:
        resp = requests.get(AGMARKNET_URL, params=params, timeout=10)
        resp.raise_for_status()
        records = resp.json().get("records", [])
        return [{
            "commodity":    r.get("commodity", commodity),
            "variety":      r.get("variety", "-"),
            "state":        r.get("state", "-"),
            "district":     r.get("district", "-"),
            "market":       r.get("market", "-"),
            "min_price":    r.get("min_price", "N/A"),
            "max_price":    r.get("max_price", "N/A"),
            "modal_price":  r.get("modal_price", "N/A"),
            "arrival_date": r.get("arrival_date", date.today().strftime("%d/%m/%Y")),
        } for r in records]
    except requests.RequestException as e:
        logger.error(f"API error for {commodity}: {e}")
        return []

def fetch_all_prices():
    results = {}
    for commodity in COMMODITIES:
        records = fetch_commodity_prices(commodity)
        if records:
            results[commodity] = records
    return results


# ── Routes ───────────────────────────────────────────
@app.route("/")
def index():
    prices = fetch_all_prices()
    last_updated = datetime.now().strftime("%d %b %Y, %I:%M %p")
    return render_template("market.html",
        prices=prices,
        last_updated=last_updated,
        refresh_seconds=AUTO_REFRESH_SECONDS)


@app.route("/api/prices")
def api_prices():
    commodity_filter = request.args.get("commodity")
    state_filter = request.args.get("state", "").strip()

    if commodity_filter:
        records = fetch_commodity_prices(commodity_filter)
    else:
        raw = fetch_all_prices()
        records = [r for rows in raw.values() for r in rows]

    if state_filter:
        records = [r for r in records if state_filter.lower() in r["state"].lower()]

    return jsonify({
        "success": True,
        "last_updated": datetime.now().strftime("%d %b %Y, %I:%M %p"),
        "count": len(records),
        "data": records,
    })


@app.route("/api/commodities")
def api_commodities():
    return jsonify({"commodities": COMMODITIES})


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
port = int(os.environ.get("PORT", 10000))
app.run(debug=False, host="0.0.0.0", port=port)
