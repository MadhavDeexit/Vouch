import os
import smtplib
from email.message import EmailMessage


def send_reset_email(to: str, token: str) -> None:
    msg = EmailMessage()
    msg["Subject"] = "Reset your Vouch password"
    msg["From"] = "no-reply@vouch.local"
    msg["To"] = to
    msg.set_content(
        f"Your password reset token (valid for 15 minutes, one use):\n\n{token}\n\n"
        "If you didn't ask for this, ignore this email."
    )
    with smtplib.SMTP(os.getenv("SMTP_HOST", "127.0.0.1"), 1025, timeout=5) as smtp:
        smtp.send_message(msg)