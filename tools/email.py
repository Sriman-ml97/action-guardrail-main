import smtplib
import logging
from email.mime.text import MIMEText

from app.core.config import settings

logger = logging.getLogger("action-guardrails")


def send_email(recipient: str, message: str, subject: str = "Action Guardrail Notification"):
    if not recipient:
        return {"status": "error", "message": "Recipient required"}

    smtp_host = getattr(settings, "smtp_host", None) or "localhost"
    smtp_port = getattr(settings, "smtp_port", None) or 1025
    smtp_user = getattr(settings, "smtp_user", None) or ""
    smtp_pass = getattr(settings, "smtp_pass", None) or ""
    sender = getattr(settings, "smtp_sender", None) or "guardrail@actionguardrails.local"

    msg = MIMEText(message)
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
            if smtp_port == 587:
                server.starttls()
            if smtp_user:
                server.login(smtp_user, smtp_pass)
            server.send_message(msg)
        logger.info("Email sent to %s via %s:%s", recipient, smtp_host, smtp_port)
        return {
            "status": "success",
            "tool": "email.send",
            "message": f"Email sent to {recipient}",
        }
    except Exception as e:
        logger.error("Failed to send email to %s: %s", recipient, e)
        return {"status": "error", "tool": "email.send", "message": str(e)}
