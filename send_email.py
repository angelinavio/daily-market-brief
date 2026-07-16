"""
Sends a multipart (HTML + plain-text fallback, optionally with an
embedded chart image) email via Gmail SMTP using an app password.

Run directly (python3 send_email.py) to send yourself a quick test email
and confirm the credentials work, before wiring this into the real brief.
"""

import os
import smtplib
import sys
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv

sys.path.insert(0, "config")
from settings import RECIPIENT_EMAIL

load_dotenv()

GMAIL_USER = os.environ.get("GMAIL_USER")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD")


def send_email(
    subject: str,
    text_body: str,
    html_body: str = None,
    to_email: str = RECIPIENT_EMAIL,
    inline_images: dict[str, bytes] = None,
) -> None:
    """
    inline_images: optional {content_id: png_bytes}. Reference an image in
    html_body with <img src="cid:<content_id>">.
    """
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
        if inline_images:
            # HTML + its embedded images travel together as multipart/related,
            # which itself becomes the "html" alternative.
            related = MIMEMultipart("related")
            related.attach(MIMEText(html_body, "html", "utf-8"))
            for content_id, image_bytes in inline_images.items():
                image = MIMEImage(image_bytes, _subtype="png")
                image.add_header("Content-ID", f"<{content_id}>")
                image.add_header("Content-Disposition", "inline", filename=f"{content_id}.png")
                related.attach(image)
            msg.attach(related)
        else:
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
