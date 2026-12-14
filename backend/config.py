"""
config.py - All file paths and settings in one place.
Every other file imports from here, so nothing is hard-coded twice.
"""
from pathlib import Path

# Project root folder (the folder that contains backend/, data/, portal/ ...)
BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
MODEL_DIR = BASE_DIR / "model"
PORTAL_DIR = BASE_DIR / "portal"
DOCS_DIR = BASE_DIR / "docs"

VERIFIED_DOMAINS_PATH = DATA_DIR / "edu_pk_domains.json"   # manually verified university domains
TRUSTED_DOMAINS_PATH = DATA_DIR / "trusted_domains.json"   # big well-known services (Google, Microsoft ...)
SHORTENERS_PATH = DATA_DIR / "shorteners.json"             # known URL-shortener services
DATASET_PATH = DATA_DIR / "dataset.csv"                    # full labelled dataset (Phase 1)
TEST_SET_PATH = DATA_DIR / "test_set.csv"                  # untouched test set (Phase 2 -> Phase 4)
DB_PATH = DATA_DIR / "campusshield_logs.db"                # redacted SQLite log

MODEL_PATH = MODEL_DIR / "campusshield_model.joblib"

# Flask server address (the extension and portal talk to this)
HOST = "127.0.0.1"
PORT = 5000

# Limits
MAX_URL_LENGTH = 2048
MAX_UPLOAD_BYTES = 5 * 1024 * 1024   # 5 MB for QR images
