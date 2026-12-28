import json
import os
import re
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

ACCOUNT_VAR = re.compile(r"^EMAIL_([1-9]\d*)_(ADDRESS|PASSWORD)$")


def load_accounts():
    values = {}
    raw_json = (os.getenv("EMAIL_SECRETS_JSON") or "").strip()
    if raw_json:
        parsed = json.loads(raw_json)
        if not isinstance(parsed, dict):
            raise ValueError("EMAIL_SECRETS_JSON must be a JSON object")
        for key, value in parsed.items():
            if ACCOUNT_VAR.match(key) and isinstance(value, str):
                values[key] = value
    for key, value in os.environ.items():
        if ACCOUNT_VAR.match(key):
            values[key] = value

    numbers = sorted({int(ACCOUNT_VAR.match(key).group(1)) for key in values})
    accounts = []
    for number in numbers:
        prefix = f"EMAIL_{number}"
        address = values.get(f"{prefix}_ADDRESS", "").strip()
        password = values.get(f"{prefix}_PASSWORD", "").strip()
        if bool(address) != bool(password):
            raise ValueError(f"Set both {prefix}_ADDRESS and {prefix}_PASSWORD")
        if address:
            accounts.append({"number": number, "address": address, "password": password})
    if not accounts:
        raise ValueError("Configure at least one EMAIL_N_ADDRESS/EMAIL_N_PASSWORD pair")
    return accounts
