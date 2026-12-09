
import os
import ssl
import smtplib

from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()


def notifications_enabled():
    return (
        os.getenv(
            "NOTIFICATIONS_ENABLED", "false"
        ).lower() == "true"
    )


def send_email(recipient, subject, body):

    if not notifications_enabled():
        return "Preview"

    host = os.getenv(
        "SMTP_HOST", "smtp.gmail.com"
    )

    port = int(
        os.getenv("SMTP_PORT", "587")
    )

    username = os.getenv("SMTP_USERNAME")
    password = os.getenv("SMTP_PASSWORD")
    sender = os.getenv("SMTP_FROM") or username

    if not all([username, password, sender]):
        raise ValueError(
            "SMTP credentials are not configured"
        )

    message = EmailMessage()

    message["From"] = sender
    message["To"] = recipient
    message["Subject"] = subject

    message.set_content(body)

    context = ssl.create_default_context()

    with smtplib.SMTP(
        host, port, timeout=20
    ) as server:

        server.ehlo()
        server.starttls(context=context)
        server.ehlo()

        server.login(username, password)
        server.send_message(message)

    return "Sent"
