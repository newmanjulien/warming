import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

import config


def connect_smtp():
    context = ssl.create_default_context()
    server = smtplib.SMTP_SSL(
        config.SMTP_SERVER, config.SMTP_PORT, context=context, timeout=30
    )
    server.login(config.EMAIL_ADDRESS, config.EMAIL_PASSWORD)
    return server


def _generate_message_id():
    domain = config.EMAIL_ADDRESS.split("@")[1]
    return make_msgid(domain=domain)


def build_email(to_email, subject, body):
    msg = EmailMessage()
    msg["From"] = formataddr((config.SENDER_NAME, config.EMAIL_ADDRESS))
    msg["To"] = to_email
    msg["Subject"] = subject.strip()
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = _generate_message_id()
    msg.set_content(body)
    return msg


def send_email(server, to_email, subject, body):
    msg = build_email(to_email, subject, body)
    server.send_message(msg)
