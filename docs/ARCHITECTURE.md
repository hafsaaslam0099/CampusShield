# CampusShield – Architecture

## High-level flow

```
 ┌────────────────────────┐     ┌──────────────────────────┐     ┌──────────────────────────┐     ┌────────────────────────┐
 │ 1. Interfaces          │     │ 2. Backend / Flask API   │     │ 3. Detection layer       │     │ 4. Result display      │
 │  • Extension popup     │ ──► │  • validation            │ ──► │  • logistic regression   │ ──► │  • right overlay panel │
 │  • Right-click menu    │     │  • SHORTENER RESOLUTION  │     │  • URL rules             │     │    (admin access shown)│
 │  • Web portal forms    │     │    FIRST                 │     │  • verified .edu.pk list │     │  • web portal report   │
 │  • QR image upload     │     │  • OpenCV QR decoding    │     │  • decision (3 labels)   │     │  • admin logs page     │
 └────────────────────────┘     └──────────────────────────┘     └──────────────────────────┘     └────────────────────────┘
```

## The 7-step pipeline and where it lives

| Step | What happens | Code |
|---|---|---|
| 1. Input validation | Only http(s) URLs or PNG/JPG/BMP/WEBP images; malformed input and non-link QR content rejected | `url_utils.validate_and_parse`, `qr_decoder.decode_qr`, `app.check_qr` |
| 2. Shortener detection | Host checked against `shorteners.json`; redirects followed hop-by-hop with HEAD requests, stopping at the first non-shortener host | `shortener.py` |
| 3. URL preparation | Scheme, host, path, query, port separated; host lower-cased, trailing dot removed, Unicode → punycode; registered domain computed | `url_utils.py` |
| 4. Feature extraction | 19 numeric features (length, digits, sub-domains, special symbols, IP use, suspicious words, …) | `features.py` |
| 5. Detection checks | ML probability + rule reasons + verified/trusted domain lists | `detector.py`, `rules.py` |
| 6. Decision | `score = ML×60 + rule points` → Higher risk / Needs review / Lower observed risk | `detector.decide` |
| 7. Result display | Overlay (extension) and report page (portal) | `extension/overlay.js`, `portal/report.html` |

## Extension message flow

```
Popup button / right-click menu
        │  (user gesture → activeTab permission granted for this tab)
        ▼
background.js ── POST /api/check-url ──► Flask (app.py) ──► detector.analyze_url()
        │                                          │
        │◄──────────── JSON result ────────────────┘   (redacted row saved in SQLite)
        ▼
chrome.scripting.insertCSS(overlay.css) + executeScript(overlay.js)
        ▼
Right-side panel on the page  ──"Open full report"──►  http://127.0.0.1:5000/report.html?url=...
```

QR images from the popup are posted straight to `/api/check-qr`; the result is then passed to
`background.js` to show in the overlay.

## API

| Method | Endpoint | Input | Output |
|---|---|---|---|
| POST | `/api/check-url` | JSON `{url, source, checked_by, role}` | result JSON |
| POST | `/api/check-qr` | form-data `image` (+ `source, checked_by, role`) | result JSON + `qr_content` |
| GET | `/api/logs?limit=100` | – | recent redacted checks |
| GET | `/api/stats` | – | counts per label |
| GET | `/api/health` | – | `{ok: true}` |

Result JSON (main fields): `risk_label`, `risk_score`, `reasons[] {text, points}`, `next_step`,
`input_url`, `final_url`, `host`, `registered_domain`, `is_verified_domain`, `is_trusted_service`,
`shortener {is_shortener, chain[], resolved, error}`, `model_probability`, `rule_points`, `features{}`.

## Model

- **Algorithm:** scikit-learn `LogisticRegression` inside a `Pipeline` with `StandardScaler`.
- **Tuning:** `GridSearchCV` over `C ∈ {0.01, 0.1, 1, 10}`, 5-fold CV, scoring = F1, on the training split only.
- **Split:** 80 % train / 20 % test (stratified, `random_state=42`). The test split is written to
  `data/test_set.csv` and used only by `evaluate.py`.
- **Why logistic regression:** small, fast, runs locally, and its weights are explainable
  (`train_model.py` prints which features push towards phishing).

## Data storage

| File | Purpose |
|---|---|
| `data/edu_pk_domains.json` | manually verified university domains (the `.edu.pk` baseline) |
| `data/trusted_domains.json` | well-known services to reduce false alarms |
| `data/shorteners.json` | shortener services to resolve first |
| `data/campusshield_logs.db` | SQLite log – host only (redacted) |
| `model/campusshield_model.joblib` | trained model |
