"""Send the digest email over Gmail SMTP (STARTTLS on 587)."""
from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from .secrets import EmailConfig

log = logging.getLogger(__name__)


def send_email(cfg: EmailConfig, subject: str, html_body: str, text_body: str) -> None:
    msg = EmailMessage()
    msg["From"] = cfg.address
    msg["To"] = cfg.recipient
    msg["Subject"] = subject
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=30) as server:
        server.starttls()
        server.login(cfg.address, cfg.password)
        server.send_message(msg)
    log.info("email sent to %s (subject=%r)", cfg.recipient, subject)
