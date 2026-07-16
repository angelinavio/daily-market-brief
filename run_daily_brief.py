"""
The main entry point: builds today's market brief and emails it to you.

Run directly (python3 run_daily_brief.py) to generate and send today's brief
right now. This is also the script that GitHub Actions runs automatically
on a schedule (see .github/workflows/daily-brief.yml).

If anything goes wrong, this script tries to send you a short "brief
failed today" email instead of failing silently, and always writes a log
line to logs/run-<date>.log.
"""

import os
import traceback
from datetime import datetime, timezone
from pathlib import Path

from build_brief import generate_brief
from chart import generate_market_chart
from render import render_html, render_plaintext
from send_email import send_email

LOG_DIR = Path(__file__).parent / "logs"

# GitHub Actions sets this automatically to "owner/repo" - no need to
# hardcode your own username anywhere. Falls back to a generic message
# when run locally (outside of GitHub Actions).
GITHUB_REPOSITORY = os.environ.get("GITHUB_REPOSITORY")
ACTIONS_URL = (
    f"https://github.com/{GITHUB_REPOSITORY}/actions"
    if GITHUB_REPOSITORY
    else "your GitHub repository's Actions tab"
)


def log_line(message: str) -> None:
    """Print to the console and append to today's local log file."""
    print(message)
    LOG_DIR.mkdir(exist_ok=True)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    timestamp = datetime.now(timezone.utc).strftime("%H:%M:%S")
    with open(LOG_DIR / f"run-{today}.log", "a") as f:
        f.write(f"[{timestamp} UTC] {message}\n")


def send_failure_alert(error: Exception) -> None:
    today = datetime.now(timezone.utc).strftime("%a, %b %d %Y")
    body = (
        "Today's market brief could not be generated, so you're getting this "
        "instead of silence.\n\n"
        f"Error: {type(error).__name__}: {error}\n\n"
        f"Full details are in the GitHub Actions run log:\n{ACTIONS_URL}\n"
    )
    try:
        send_email(subject=f"Market Brief FAILED - {today}", text_body=body)
        log_line("Sent failure alert email.")
    except Exception as email_error:
        log_line(f"Also failed to send the failure alert email: {email_error}")


def main():
    try:
        log_line("Starting run: generating today's brief...")
        brief_data, market_data, usage = generate_brief()

        chart_bytes = generate_market_chart(market_data)
        inline_images = {"market-chart": chart_bytes} if chart_bytes else None

        text_body = render_plaintext(brief_data)
        html_body = render_html(brief_data, has_chart=bool(chart_bytes))

        today = datetime.now(timezone.utc).strftime("%a, %b %d %Y")
        subject = f"Market Brief - {today}"

        log_line("Sending email...")
        send_email(
            subject=subject,
            text_body=text_body,
            html_body=html_body,
            inline_images=inline_images,
        )

        log_line(
            f"Done. Sent '{subject}'. "
            f"[tokens used: input={usage.input_tokens}, output={usage.output_tokens}]"
        )
    except Exception as error:
        log_line(f"RUN FAILED: {type(error).__name__}: {error}")
        log_line(traceback.format_exc())
        send_failure_alert(error)
        raise  # re-raise so GitHub Actions still marks this run as failed


if __name__ == "__main__":
    main()
