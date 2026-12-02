import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

import config


def connect_smtp(account):
    context = ssl.create_default_context()
    server = smtplib.SMTP_SSL(
        config.SMTP_SERVER, config.SMTP_PORT, context=context, timeout=30
    )
    server.login(account["address"], account["password"])
    return server


def _generate_message_id(address):
    domain = address.split("@")[1]
    return make_msgid(domain=domain)


def build_email(account, to_email, subject, body):
    msg = EmailMessage()
    msg["From"] = formataddr((config.SENDER_NAME, account["address"]))
    msg["To"] = to_email
    msg["Subject"] = subject.strip()
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = _generate_message_id(account["address"])
    msg.set_content(body)
    return msg


def send_email(server, account, to_email, subject, body):
    msg = build_email(account, to_email, subject, body)
    server.send_message(msg)
