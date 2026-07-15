"""
Sends a multipart (HTML + plain-text fallback) email via Gmail SMTP using
an app password.

Run directly (python3 send_email.py) to send yourself a quick test email
and confirm the credentials work, before wiring this into the real brief.
"""

import os
import smtplib
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv

sys.path.insert(0, "config")
from settings import RECIPIENT_EMAIL

load_dotenv()

GMAIL_USER = os.environ.get("GMAIL_USER")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD")


def send_email(subject: str, text_body: str, html_body: str = None, to_email: str = RECIPIENT_EMAIL) -> None:
    if not GMAIL_USER or not GMAIL_APP_PASSWORD:
        raise RuntimeError("GMAIL_USER / GMAIL_APP_PASSWORD not set in .env")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = GMAIL_USER
    msg["To"] = to_email

    # Attach in order of preference: plain text first, HTML last - email
    # clients render the last part they're capable of displaying.
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    if html_body:
        msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
        server.sendmail(GMAIL_USER, [to_email], msg.as_string())


if __name__ == "__main__":
    send_email(
        subject="Market Brief - test email",
        text_body="This is a test email from your market brief system. If you're reading this, the Gmail SMTP setup works!",
    )
    print(f"Test email sent to {RECIPIENT_EMAIL}. Check your inbox.")
