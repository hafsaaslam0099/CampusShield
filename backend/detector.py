"""
detector.py - The full detection pipeline (steps 1 to 6) in ONE function: analyze_url().

  1. Input validation          (url_utils)
  2. Shortener pre-resolution  (shortener)
  3. URL preparation           (url_utils)
  4. Feature extraction        (features)
  5. Detection checks          (ML model + rules + verified .edu.pk list)
  6. Decision                  (Higher risk / Needs review / Lower observed risk)

Step 7 (display) is done by the extension overlay and the web portal.
"""
import json
from datetime import datetime, timezone

import joblib

import shortener
from config import MODEL_PATH, TRUSTED_DOMAINS_PATH, VERIFIED_DOMAINS_PATH
from features import extract_features, features_as_dict
from rules import check_rules
from url_utils import validate_and_parse

VERIFIED_DOMAINS = set(json.loads(VERIFIED_DOMAINS_PATH.read_text()))
TRUSTED_DOMAINS = set(json.loads(TRUSTED_DOMAINS_PATH.read_text()))

# Decision thresholds on the 0-100 risk score
HIGH_RISK_SCORE = 60
REVIEW_SCORE = 35

NEXT_STEPS = {
    "Higher risk": "Do NOT open this link or enter any password. Report it to your university IT helpdesk.",
    "Needs review": "Be careful. Open the official university website yourself (type the address) instead of using this link.",
    "Lower observed risk": "No strong warning signs found. Still, never share your password through links in messages.",
}

_model = None


def get_model():
    """Load the trained model once and keep it in memory."""
    global _model
    if _model is None:
        if not MODEL_PATH.exists():
            raise RuntimeError("Model not trained yet. Run:  python backend/train_model.py")
        _model = joblib.load(MODEL_PATH)["model"]
    return _model


def decide(score):
    if score >= HIGH_RISK_SCORE:
        return "Higher risk"
    if score >= REVIEW_SCORE:
        return "Needs review"
    return "Lower observed risk"


def analyze_url(raw_url, follow_shorteners=True):
    # ---- Step 1 + 3: validate and parse (raises InvalidURL on bad input) ----
    parts = validate_and_parse(raw_url)
    input_url = parts["url"]

    # ---- Step 2: shortener pre-resolution ----
    short_info = {"is_shortener": False, "chain": [input_url], "resolved": False, "error": None}
    if shortener.is_shortener(parts["host"]):
        short_info["is_shortener"] = True
        if follow_shorteners:
            short_info.update(shortener.resolve(input_url))
            if short_info["resolved"]:
                parts = validate_and_parse(short_info["final_url"])   # analyse the REAL destination

    # ---- Step 4: features ----
    features = extract_features(parts)

    # ---- Step 5: ML model + rules ----
    model_probability = float(get_model().predict_proba([features])[0][1])
    reasons = check_rules(parts, VERIFIED_DOMAINS, TRUSTED_DOMAINS)

    if short_info["is_shortener"]:
        if short_info["resolved"]:
            reasons.append({"text": f"Shortened link: real destination is {parts['host']}.", "points": 5})
        else:
            reasons.append({"text": "Shortened link whose real destination could not be found.", "points": 20})
        if len(short_info["chain"]) > 3:
            reasons.append({"text": f"Link bounces through {len(short_info['chain']) - 1} redirects.", "points": 10})

    # ---- Step 6: decision ----
    # ML can add up to 60 points, rules add/subtract their points. Final score is 0-100.
    rule_points = sum(r["points"] for r in reasons)
    score = round(model_probability * 60 + rule_points)
    score = max(0, min(100, score))
    label = decide(score)

    return {
        "ok": True,
        "input_url": input_url,
        "final_url": parts["url"],
        "host": parts["host"],
        "registered_domain": parts["registered_domain"],
        "scheme": parts["scheme"],
        "is_verified_domain": parts["registered_domain"] in VERIFIED_DOMAINS,
        "is_trusted_service": parts["registered_domain"] in TRUSTED_DOMAINS,
        "shortener": short_info,
        "model_probability": round(model_probability, 3),
        "rule_points": rule_points,
        "risk_score": score,
        "risk_label": label,
        "reasons": sorted(reasons, key=lambda r: -r["points"]),
        "next_step": NEXT_STEPS[label],
        "features": features_as_dict(parts),
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
