"""Load secrets from .secrets/ — OpenAI key (openai.pem) and Gmail creds (email.env).

Nothing here is ever logged or committed; .secrets/ is git-ignored.
"""
from __future__ import annotations

from dataclasses import dataclass

from dotenv import dotenv_values

from . import config


@dataclass(frozen=True)
class EmailConfig:
    address: str
    password: str
    smtp_host: str
    smtp_port: int
    recipient: str


def load_openai_key() -> str:
    path = config.SECRETS_DIR / "openai.pem"
    if not path.exists():
        raise FileNotFoundError(f"OpenAI key not found at {path}")
    key = path.read_text(encoding="utf-8").strip()
    if not key:
        raise ValueError(f"OpenAI key file {path} is empty")
    return key


def load_email_config() -> EmailConfig:
    path = config.SECRETS_DIR / "email.env"
    if not path.exists():
        raise FileNotFoundError(f"Email config not found at {path}")
    values = dotenv_values(path)
    try:
        return EmailConfig(
            address=values["EMAIL_ADDRESS"],
            password=values["EMAIL_PASSWORD"],
            smtp_host=values.get("EMAIL_SMTP_HOST", "smtp.gmail.com"),
            smtp_port=int(values.get("EMAIL_SMTP_PORT", "587")),
            recipient=values.get("EMAIL_HOME_ADDRESS") or values["EMAIL_ADDRESS"],
        )
    except KeyError as exc:  # pragma: no cover - config error path
        raise ValueError(f"Missing required key {exc} in {path}") from exc
