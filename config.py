import json
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

SMTP_SERVER = os.getenv("SMTP_SERVER") or "mail.privateemail.com"
SMTP_PORT = 465
SENDER_NAME = "Julien Newman"

CATEGORIES = ["coworking", "hotels", "restaurants"]
CONTACTS_DIR = BASE_DIR / "contacts"
TEMPLATES_DIR = BASE_DIR / "templates"
STATE_FILE = BASE_DIR / "state.json"

MAX_EMAILS_PER_RUN = 2
MIN_DELAY_SECONDS = 30
MAX_DELAY_SECONDS = 120


def load_accounts():
    raw = (os.getenv("ACCOUNTS_JSON") or "").strip()
    if not raw:
        raise ValueError("Set ACCOUNTS_JSON to a JSON list of account objects")
    try:
        entries = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"ACCOUNTS_JSON is not valid JSON: {exc}") from exc
    if not isinstance(entries, list):
        raise ValueError("ACCOUNTS_JSON must be a JSON array")

    accounts = []
    for number, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            raise ValueError(f"Account #{number} in ACCOUNTS_JSON must be an object")
        address = str(entry.get("address") or "").strip()
        password = str(entry.get("password") or "").strip()
        if not address or not password:
            raise ValueError(f"Account #{number} in ACCOUNTS_JSON needs both address and password")
        accounts.append({"number": number, "address": address, "password": password})

    if not accounts:
        raise ValueError("Configure at least one account in ACCOUNTS_JSON")
    return accounts
