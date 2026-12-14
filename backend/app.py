"""
app.py - PHASE 2 (Muhammad Abdullah): The shared Flask backend API.

Both the Chrome extension and the web portal call these endpoints:
  POST /api/check-url   JSON {url, source, checked_by, role}   -> risk result
  POST /api/check-qr    form-data: image (+ source, checked_by, role) -> risk result
  GET  /api/logs        recent (redacted) checks for the admin page
  GET  /api/stats       counts per risk label
  GET  /api/health      is the server running?
The web portal itself (portal/ folder) is served at http://127.0.0.1:5000/

Run:  python backend/app.py
"""
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

import database
from config import HOST, MAX_UPLOAD_BYTES, PORT, PORTAL_DIR
from detector import analyze_url
from qr_decoder import ALLOWED_EXTENSIONS, QRError, decode_qr
from url_utils import InvalidURL, validate_and_parse

app = Flask(__name__, static_folder=str(PORTAL_DIR), static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES + 100_000

# Only the extension and the local portal may call the API from a browser
CORS(app, resources={r"/api/*": {"origins": [r"chrome-extension://.*",
                                             f"http://{HOST}:{PORT}", f"http://localhost:{PORT}"]}})

database.init_db()


def who_is_checking(data):
    """Read the optional name/role sent by the extension, with safe defaults."""
    name = str(data.get("checked_by") or "anonymous").strip()[:40]
    role = "admin" if data.get("role") == "admin" else "student"
    source = str(data.get("source") or "portal").strip()[:20]
    return name, role, source


def error(message, status=400):
    return jsonify({"ok": False, "error": message}), status


def run_check(url, data, extra=None):
    """Analyse the URL, save a redacted log entry, return JSON."""
    name, role, source = who_is_checking(data)
    try:
        result = analyze_url(url)
    except InvalidURL as e:
        return error(str(e))
    except RuntimeError as e:          # model missing
        return error(str(e), 500)
    database.log_check(result, source, name, role)
    result["checked_by"] = name
    result["role"] = role
    result.update(extra or {})
    return jsonify(result)


# ------------------------------------------------------------------ pages
@app.route("/")
def portal_home():
    return send_from_directory(PORTAL_DIR, "index.html")


# ------------------------------------------------------------------ API
@app.route("/api/health")
def health():
    return jsonify({"ok": True, "service": "CampusShield"})


@app.route("/api/check-url", methods=["POST"])
def check_url():
    data = request.get_json(silent=True) or {}
    return run_check(data.get("url"), data)


@app.route("/api/check-qr", methods=["POST"])
def check_qr():
    image = request.files.get("image")
    if image is None or not image.filename:
        return error("Please choose a QR-code image to upload.")
    extension = image.filename.rsplit(".", 1)[-1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        return error("Unsupported file type. Use PNG, JPG, BMP or WEBP.")

    try:
        qr_text = decode_qr(image.read())
    except QRError as e:
        return error(str(e))

    # QR codes can hold Wi-Fi passwords, phone numbers, plain text... we only accept web links
    try:
        validate_and_parse(qr_text)
    except InvalidURL:
        return error(f"The QR code does not contain a supported web link. It contains: {qr_text[:100]}")

    data = dict(request.form)
    data.setdefault("source", "qr")
    return run_check(qr_text, data, extra={"qr_content": qr_text})


@app.route("/api/logs")
def logs():
    limit = max(1, min(request.args.get("limit", 100, type=int), 500))
    return jsonify({"ok": True, "checks": database.recent_checks(limit)})


@app.route("/api/stats")
def stats():
    return jsonify({"ok": True, "stats": database.get_stats()})


@app.errorhandler(413)
def too_large(_):
    return error("The uploaded file is too large (max 5 MB).", 413)


if __name__ == "__main__":
    print(f"CampusShield running on http://{HOST}:{PORT}")
    app.run(host=HOST, port=PORT, debug=False)
