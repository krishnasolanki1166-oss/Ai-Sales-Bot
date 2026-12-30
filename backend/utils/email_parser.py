from __future__ import annotations

import re
from email.utils import parseaddr
from typing import Any

PHONE_PATTERN = re.compile(
    r"(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}"
)
EMAIL_PATTERN = re.compile(
    r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
)
COMPANY_PATTERNS = [
    re.compile(r"(?:company|organization|org)\s*:\s*(.+)", re.I),
    re.compile(r"at\s+([A-Z][\w\s&.-]{2,40})", re.I),
]


def parse_sender(from_header: str) -> tuple[str, str]:
    name, email = parseaddr(from_header)
    return (name or email.split("@")[0]).strip(), email.strip().lower()


def extract_email(text: str) -> str | None:
    if not text:
        return None
    for match in EMAIL_PATTERN.finditer(text):
        email = match.group(0).lower()
        if not email.endswith((".png", ".jpg", ".gif")):
            return email
    return None


def extract_phone(text: str) -> str | None:
    match = PHONE_PATTERN.search(text)
    return match.group(0) if match else None


def extract_company(text: str, email: str) -> str | None:
    for pattern in COMPANY_PATTERNS:
        match = pattern.search(text)
        if match:
            return match.group(1).strip()[:255]
    domain = email.split("@")[-1] if "@" in email else ""
    if domain and domain not in ("gmail.com", "yahoo.com", "hotmail.com", "outlook.com"):
        return domain.split(".")[0].title()
    return None


def decode_message_body(payload: dict[str, Any]) -> str:
    if not payload:
        return ""

    if payload.get("body", {}).get("data"):
        import base64

        data = payload["body"]["data"]
        return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")

    parts = payload.get("parts") or []
    texts: list[str] = []
    for part in parts:
        mime = part.get("mimeType", "")
        if mime == "text/plain":
            texts.append(decode_message_body(part))
        elif "parts" in part:
            texts.append(decode_message_body(part))
    return "\n".join(t for t in texts if t).strip()
