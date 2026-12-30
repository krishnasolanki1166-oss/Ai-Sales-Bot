from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from config import Settings

logger = logging.getLogger(__name__)

DEFAULT_REDIRECT = "http://localhost:8000/api/gmail/callback"


def load_credentials_json(path: str) -> dict[str, Any] | None:
    cred_path = Path(path)
    if not cred_path.exists():
        return None
    try:
        return json.loads(cred_path.read_text())
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Could not read credentials.json: %s", exc)
        return None


def get_oauth_client_type(credentials: dict[str, Any] | None) -> str | None:
    if not credentials:
        return None
    if "web" in credentials:
        return "web"
    if "installed" in credentials:
        return "installed"
    return None


def list_redirect_uris_from_credentials(credentials: dict[str, Any] | None) -> list[str]:
    if not credentials:
        return []
    for key in ("web", "installed"):
        block = credentials.get(key)
        if isinstance(block, dict):
            uris = block.get("redirect_uris")
            if isinstance(uris, list):
                return [str(u) for u in uris]
    return []


def resolve_redirect_uri(settings: Settings) -> str:
    """
    Pick the redirect URI sent to Google. Must match an Authorized redirect URI
    in Google Cloud Console exactly (scheme, host, port, path).
    """
    env_uri = (settings.gmail_redirect_uri or "").strip()
    credentials = load_credentials_json(settings.gmail_credentials_path)
    file_uris = list_redirect_uris_from_credentials(credentials)

    # Explicit .env override always wins when set to something other than default
    if env_uri and env_uri != DEFAULT_REDIRECT:
        return env_uri

    # Prefer callback path registered in credentials.json
    for uri in file_uris:
        if uri.rstrip("/") == DEFAULT_REDIRECT.rstrip("/"):
            return uri
    for uri in file_uris:
        if "/api/gmail/callback" in uri:
            return uri

    # Desktop clients often only list http://localhost — warn via logs
    if file_uris:
        chosen = file_uris[0]
        if chosen in ("http://localhost", "http://localhost/") and env_uri == DEFAULT_REDIRECT:
            logger.warning(
                "credentials.json redirect is %s but app uses %s. "
                "Add %s to Google Cloud → Credentials → Authorized redirect URIs.",
                chosen,
                DEFAULT_REDIRECT,
                DEFAULT_REDIRECT,
            )
        return env_uri or DEFAULT_REDIRECT

    return env_uri or DEFAULT_REDIRECT


def oauth_setup_instructions(settings: Settings) -> dict[str, Any]:
    credentials = load_credentials_json(settings.gmail_credentials_path)
    redirect_uri = resolve_redirect_uri(settings)
    client_type = get_oauth_client_type(credentials)
    file_uris = list_redirect_uris_from_credentials(credentials)

    return {
        "redirect_uri": redirect_uri,
        "oauth_client_type": client_type,
        "redirect_uris_in_credentials": file_uris,
        "google_console_steps": [
            "Open https://console.cloud.google.com/apis/credentials",
            "Click your OAuth 2.0 Client ID (use type: Web application)",
            "Under Authorized redirect URIs, add this EXACT value:",
            redirect_uri,
            "Save, wait 1–2 minutes, then try Connect Gmail again",
        ],
        "common_mistakes": [
            "Using Desktop client without adding the full callback URL",
            "Adding http://127.0.0.1:8000/... instead of http://localhost:8000/...",
            "Adding the frontend URL (port 5173) instead of the backend (port 8000)",
            "Trailing slash mismatch — must match exactly",
        ],
    }
