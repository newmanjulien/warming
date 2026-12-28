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


def load_accounts():
    numbers = sorted({
        int(m.group(1))
        for key in os.environ
        if (m := re.fullmatch(r"EMAIL_(\d+)_(ADDRESS|PASSWORD)", key))
    })
    accounts = []
    for number in numbers:
        prefix = f"EMAIL_{number}"
        address = (os.getenv(f"{prefix}_ADDRESS") or "").strip()
        password = (os.getenv(f"{prefix}_PASSWORD") or "").strip()
        if bool(address) != bool(password):
            raise ValueError(f"Set both {prefix}_ADDRESS and {prefix}_PASSWORD")
        if address:
            accounts.append({"number": number, "address": address, "password": password})
    if not accounts:
        raise ValueError("Configure at least one EMAIL_N_ADDRESS/EMAIL_N_PASSWORD pair")
    return accounts
