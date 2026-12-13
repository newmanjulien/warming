import csv
import json
import random
import smtplib
import sys
import time
from datetime import datetime, timezone

import config
from email_sender import connect_smtp, send_email

FIELDNAMES = ["Email", "Sent", "Sender"]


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


def load_templates(category):
    path = config.TEMPLATES_DIR / f"{category}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    subjects = [s.strip() for s in data.get("subjects", []) if s.strip()]
    bodies = [b for b in data.get("bodies", []) if b.strip()]
    if not subjects or not bodies:
        raise ValueError(f"Template {path.name} must have non-empty subjects and bodies")
    return subjects, bodies


def contacts_path(category):
    return config.CONTACTS_DIR / f"{category}.csv"


def load_contacts(category):
    path = contacts_path(category)
    if not path.exists():
        return []
    with open(path, mode="r", encoding="utf-8", newline="") as f:
        return [
            {field: (row.get(field) or "").strip() for field in FIELDNAMES}
            for row in csv.DictReader(f)
            if (row.get("Email") or "").strip()
        ]


def save_contacts(category, contacts):
    path = contacts_path(category)
    temp_file = path.with_suffix(".csv.tmp")
    with open(temp_file, mode="w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(contacts)
    temp_file.replace(path)


def _email_domain(address):
    parts = address.rsplit("@", 1)
    return parts[1].lower() if len(parts) == 2 else ""


def select_next_category(last_category):
    """Cycle through CATEGORIES in order, returning the next one with unsent contacts."""
    categories = config.CATEGORIES
    if last_category in categories:
        start_idx = (categories.index(last_category) + 1) % len(categories)
    else:
        start_idx = 0

    ordered = categories[start_idx:] + categories[:start_idx]
    for category in ordered:
        contacts = load_contacts(category)
        pending = [c for c in contacts if not c["Sent"]]
        if pending:
            return category, contacts, pending

    return None, [], []


def get_sender():
    try:
        accounts = config.load_accounts()
    except ValueError as exc:
        print(f"Config error: {exc}")
        sys.exit(1)
    return config.select_account(accounts)


def main():
    state = load_state()
    category, contacts, pending = select_next_category(state.get("last_category"))

    attempts = 0
    sent_count = 0
    rejected_count = 0
    errors = 0
    sender = None
    seen_domains = set()

    if category and pending:
        subjects, bodies = load_templates(category)
        sender = get_sender()
        print(f"Category: {category} | Sending from {sender['address']}")
        try:
            with connect_smtp(sender) as server:
                for contact in pending:
                    if attempts >= config.MAX_EMAILS_PER_RUN:
                        break

                    to_email = contact["Email"]
                    domain = _email_domain(to_email)
                    if domain and domain in seen_domains:
                        continue

                    subject = random.choice(subjects)
                    body = random.choice(bodies)

                    if attempts > 0:
                        time.sleep(
                            random.randint(
                                config.MIN_DELAY_SECONDS, config.MAX_DELAY_SECONDS
                            )
                        )

                    attempts += 1
                    try:
                        send_email(server, sender, to_email, subject, body)
                        contact["Sent"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                        contact["Sender"] = sender["address"]
                        save_contacts(category, contacts)
                        if domain:
                            seen_domains.add(domain)
                        sent_count += 1
                        print(f"Sent [{category}] email to {to_email} (Subject: {subject})")
                    except smtplib.SMTPRecipientsRefused as exc:
                        contact["Sent"] = f"FAILED:{datetime.now(timezone.utc).isoformat(timespec='seconds')}"
                        contact["Sender"] = sender["address"]
                        save_contacts(category, contacts)
                        rejected_count += 1
                        print(f"Recipient refused for {to_email}, marked failed: {exc}")
                        continue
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

    remaining = sum(1 for c in contacts if not c["Sent"])

    print("\n--- Run Summary ---")
    print(f"Category:         {category or 'none'}")
    print(f"Sender:           {sender['address'] if sender else 'none'}")
    print(f"SMTP attempts:    {attempts}")
    print(f"Emails sent:      {sent_count}")
    print(f"Rejected emails:  {rejected_count}")
    print(f"Remaining unsent: {remaining} (in {category or 'none'})")
    print(f"Sending errors:   {errors}")

    if errors > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
