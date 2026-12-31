import csv
import json
import random
import smtplib
import ssl
import sys
import time
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

import config

ROUNDS = (
    (1, "Sent", "Sender", "", "Inquiry: "),
    (2, "Sent_2", "Sender_2", "_round2", "Following up: "),
)
FIELDNAMES = ["Email", "Sent", "Sender", "Sent_2", "Sender_2"]


def load_state():
    if not config.STATE_FILE.exists():
        return {"last_category": None}
    try:
        return json.loads(config.STATE_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {"last_category": None}


def save_state(state):
    temp_file = config.STATE_FILE.with_suffix(".json.tmp")
    temp_file.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    temp_file.replace(config.STATE_FILE)


def load_templates(category, suffix=""):
    path = config.TEMPLATES_DIR / f"{category}{suffix}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    subjects = [s.strip() for s in data.get("subjects", []) if s.strip()]
    bodies = [b for b in data.get("bodies", []) if b.strip()]
    if not subjects or not bodies:
        raise ValueError(f"Template {path.name} must have non-empty subjects and bodies")
    return subjects, bodies


def load_contacts(category):
    path = config.CONTACTS_DIR / f"{category}.csv"
    if not path.exists():
        return []
    with open(path, mode="r", encoding="utf-8", newline="") as f:
        return [
            {field: (row.get(field) or "").strip() for field in FIELDNAMES}
            for row in csv.DictReader(f)
            if (row.get("Email") or "").strip()
        ]


def save_contacts(category, contacts):
    path = config.CONTACTS_DIR / f"{category}.csv"
    temp_file = path.with_suffix(".csv.tmp")
    with open(temp_file, mode="w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(contacts)
    temp_file.replace(path)


def select_next_category(last_category):
    """Cycle through CATEGORIES in order, finishing each round across all lists before starting the next."""
    categories = config.CATEGORIES
    start_idx = (categories.index(last_category) + 1) % len(categories) if last_category in categories else 0
    ordered = categories[start_idx:] + categories[:start_idx]

    cache = {}
    for round_info in ROUNDS:
        sent_field = round_info[1]
        for category in ordered:
            if category not in cache:
                cache[category] = load_contacts(category)
            contacts = cache[category]
            pending = [c for c in contacts if not c[sent_field]]
            if pending:
                return round_info, category, contacts, pending

    return None, None, [], []


def pick_batch(pending, limit):
    """Select up to `limit` contacts with distinct email domains."""
    batch = []
    seen_domains = set()
    for contact in pending:
        domain = contact["Email"].rsplit("@", 1)[-1].lower() if "@" in contact["Email"] else ""
        if domain and domain in seen_domains:
            continue
        batch.append(contact)
        if domain:
            seen_domains.add(domain)
        if len(batch) >= limit:
            break
    return batch


def connect_smtp(account):
    server = smtplib.SMTP_SSL(
        config.SMTP_SERVER, config.SMTP_PORT, context=ssl.create_default_context(), timeout=30
    )
    server.login(account["address"], account["password"])
    return server


def send_email(server, account, to_email, subject, body):
    msg = EmailMessage()
    msg["From"] = formataddr((config.SENDER_NAME, account["address"]))
    msg["To"] = to_email
    msg["Subject"] = subject.strip()
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=account["address"].split("@")[1])
    msg.set_content(body)
    server.send_message(msg)


def main():
    state = load_state()
    round_info, category, contacts, pending = select_next_category(state.get("last_category"))
    if not category:
        print("All rounds complete — nothing left to send.")
        return

    round_num, sent_field, sender_field, template_suffix, subject_prefix = round_info
    subjects, bodies = load_templates(category, template_suffix)
    try:
        sender = random.choice(config.load_accounts())
    except ValueError as exc:
        print(f"Config error: {exc}")
        sys.exit(1)

    batch = pick_batch(pending, config.MAX_EMAILS_PER_RUN)
    attempts = 0
    sent_count = 0
    rejected_count = 0
    errors = 0

    print(f"Round {round_num} | Category: {category} | Sending from {sender['address']}")
    try:
        with connect_smtp(sender) as server:
            for i, contact in enumerate(batch):
                if i > 0:
                    time.sleep(random.randint(config.MIN_DELAY_SECONDS, config.MAX_DELAY_SECONDS))

                to_email = contact["Email"]
                subject = f"{subject_prefix}{random.choice(subjects)}"
                body = random.choice(bodies)
                attempts += 1
                try:
                    send_email(server, sender, to_email, subject, body)
                    contact[sent_field] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                    contact[sender_field] = sender["address"]
                    save_contacts(category, contacts)
                    sent_count += 1
                    print(f"Sent [{category}] email to {to_email} (Subject: {subject})")
                except smtplib.SMTPRecipientsRefused as exc:
                    contact[sent_field] = f"FAILED:{datetime.now(timezone.utc).isoformat(timespec='seconds')}"
                    contact[sender_field] = sender["address"]
                    save_contacts(category, contacts)
                    rejected_count += 1
                    print(f"Recipient refused for {to_email}, marked failed: {exc}")
                except (smtplib.SMTPException, OSError) as exc:
                    errors += 1
                    print(f"Failed to send email to {to_email}: {exc}")
                    break
    except (smtplib.SMTPException, OSError) as exc:
        errors += 1
        print(f"SMTP connection error: {exc}")

    if sent_count > 0:
        state["last_category"] = category
        save_state(state)

    remaining = sum(1 for c in contacts if not c[sent_field])

    print("\n--- Run Summary ---")
    print(f"Round:            {round_num}")
    print(f"Category:         {category}")
    print(f"Sender:           {sender['address']}")
    print(f"SMTP attempts:    {attempts}")
    print(f"Emails sent:      {sent_count}")
    print(f"Rejected emails:  {rejected_count}")
    print(f"Remaining unsent: {remaining} (in {category})")
    print(f"Sending errors:   {errors}")

    if errors > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
