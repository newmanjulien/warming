import csv
import random
import smtplib
import sys
import time
from datetime import datetime, timezone

import config
from email_sender import connect_smtp, send_email

FIELDNAMES = ["Email", "Sent", "Sender"]


def load_template(filename):
    return (config.TEMPLATES_DIR / filename).read_text(encoding="utf-8")


def load_contacts():
    with open(config.CONTACTS_FILE, mode="r", encoding="utf-8", newline="") as f:
        return [
            {field: row.get(field) or "" for field in FIELDNAMES}
            for row in csv.DictReader(f)
        ]


def save_contacts(contacts):
    temp_file = config.CONTACTS_FILE.with_suffix(".csv.tmp")
    with open(temp_file, mode="w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(contacts)
    temp_file.replace(config.CONTACTS_FILE)


def get_sender():
    try:
        accounts = config.load_accounts()
    except ValueError as exc:
        print(f"Config error: {exc}")
        sys.exit(1)
    return config.select_account(accounts)


def main():
    subject = load_template("subject.txt")
    body = load_template("body.txt")

    contacts = load_contacts()
    pending = [c for c in contacts if not c["Sent"]]

    attempts = 0
    sent_count = 0
    errors = 0

    sender = None
    if pending:
        sender = get_sender()
        print(f"Sending from {sender['address']}")
        try:
            with connect_smtp(sender) as server:
                for contact in pending:
                    if attempts >= config.MAX_EMAILS_PER_RUN:
                        break

                    to_email = contact["Email"]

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
                        save_contacts(contacts)
                        sent_count += 1
                        print(f"Sent email to {to_email}")
                    except (smtplib.SMTPException, OSError) as exc:
                        errors += 1
                        print(f"Failed to send email to {to_email}: {exc}")
                        break
        except (smtplib.SMTPException, OSError) as exc:
            errors += 1
            print(f"SMTP connection error: {exc}")

    remaining = sum(1 for c in contacts if not c["Sent"])

    print("\n--- Run Summary ---")
    print(f"Sender:           {sender['address'] if sender else 'none'}")
    print(f"SMTP attempts:    {attempts}")
    print(f"Emails sent:      {sent_count}")
    print(f"Remaining unsent: {remaining}")
    print(f"Sending errors:   {errors}")

    if errors > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
