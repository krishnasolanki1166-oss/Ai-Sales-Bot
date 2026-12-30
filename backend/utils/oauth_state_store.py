from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any

from google_auth_oauthlib.flow import Flow

from config import get_settings

logger = logging.getLogger(__name__)
STATE_TTL_SECONDS = 600


def _state_dir() -> Path:
    settings = get_settings()
    db_path = settings.database_url.replace("sqlite:///", "")
    if db_path.startswith(":"):
        base = Path(__file__).resolve().parent.parent / "data"
    else:
        base = Path(db_path).parent
    state_dir = base / "oauth_states"
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir


def _extract_code_verifier(flow: Flow) -> str | None:
    """Read PKCE verifier generated during authorization_url()."""
    verifier = getattr(flow, "code_verifier", None)
    if verifier:
        return str(verifier)

    session = flow.oauth2session
    verifier = getattr(session, "code_verifier", None)
    if verifier:
        return str(verifier)

    client = getattr(session, "_client", None)
    if client is not None:
        verifier = getattr(client, "code_verifier", None)
        if verifier:
            return str(verifier)

    return None


def save_flow_state(state: str, flow: Flow, redirect_uri: str) -> None:
    code_verifier = _extract_code_verifier(flow)
    if not code_verifier:
        logger.warning("No PKCE code_verifier found on OAuth flow; callback may fail")

    payload: dict[str, Any] = {
        "code_verifier": code_verifier,
        "redirect_uri": redirect_uri,
        "created_at": time.time(),
    }
    path = _state_dir() / f"{state}.json"
    path.write_text(json.dumps(payload))
    logger.debug("Saved OAuth PKCE state for %s", state[:8])


def load_flow_state(state: str) -> dict[str, Any] | None:
    path = _state_dir() / f"{state}.json"
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text())
        created = payload.get("created_at", 0)
        if time.time() - created > STATE_TTL_SECONDS:
            path.unlink(missing_ok=True)
            logger.warning("OAuth state expired for %s", state[:8])
            return None
        return payload
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Failed to load OAuth state: %s", exc)
        return None
    finally:
        path.unlink(missing_ok=True)
