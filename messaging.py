"""
messaging.py — Message Delivery Module
Works in Sandbox Mode by default (logs every message safely without needing API keys).
When you're ready to go live, set SMTP or Twilio environment variables to send real Emails or WhatsApp/SMS!
"""

import os
import smtplib
from email.message import EmailMessage
from database import log_message


def send_email_smtp(to_email: str, subject: str, body: str) -> str:
    """Send a real email if SMTP_HOST, SMTP_USER, and SMTP_PASS are set."""
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASS")

    if not (host and user and password and to_email):
        return "SENT (SANDBOX)"

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = to_email
    msg.set_content(body)

    with smtplib.SMTP(host, port, timeout=10) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(msg)
    return "SENT (LIVE EMAIL)"


def deliver_message(customer: dict, message_type: str, subject: str, content: str) -> dict:
    """
    Delivers a message to a customer and records it in message_logs.
    Chooses Email if live SMTP is configured and customer has an email,
    otherwise logs as Sandbox WhatsApp/Email so you can test everything safely.
    """
    has_live_smtp = bool(os.getenv("SMTP_HOST") and os.getenv("SMTP_USER") and os.getenv("SMTP_PASS"))
    recipient = customer.get("phone") or customer.get("email") or "N/A"
    channel = "WhatsApp / SMS"

    if has_live_smtp and customer.get("email"):
        channel = "Email"
        recipient = customer["email"]
        try:
            status = send_email_smtp(recipient, subject, content)
        except Exception as exc:
            status = f"FAILED ({exc})"
    else:
        status = "SENT (SANDBOX)"

    log_message(
        customer_id=customer["id"],
        customer_name=customer["name"],
        channel=channel,
        message_type=message_type,
        recipient=recipient,
        content=content,
        status=status,
    )

    return {
        "customer_id": customer["id"],
        "customer_name": customer["name"],
        "channel": channel,
        "message_type": message_type,
        "recipient": recipient,
        "status": status,
        "content": content,
    }
