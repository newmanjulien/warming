import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
SMTP_SERVER = os.getenv("SMTP_SERVER")
SMTP_PORT = 465
SENDER_NAME = "Julien Newman"

CONTACTS_FILE = BASE_DIR / "contacts.csv"
TEMPLATES_DIR = BASE_DIR / "templates"

MAX_EMAILS_PER_RUN = 10
MIN_DELAY_SECONDS = 30
MAX_DELAY_SECONDS = 120
