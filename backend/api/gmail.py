from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.deps import get_db_session
from models.lead import Lead
from services.gmail_service import GmailService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/gmail", tags=["gmail"])


@router.get("/status")
def gmail_status() -> dict:
    gmail = GmailService()
    setup_hint = None
    if not gmail.is_configured:
        setup_hint = (
            "Add credentials.json to the backend folder, or set "
            "GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env"
        )
    oauth_setup = gmail.get_oauth_setup()
    return {
        "configured": gmail.is_configured,
        "authenticated": gmail.is_authenticated,
        "leads_label": gmail.settings.gmail_leads_label,
        "setup_hint": setup_hint,
        "redirect_uri": oauth_setup["redirect_uri"],
        "oauth_client_type": oauth_setup.get("oauth_client_type"),
        "redirect_uris_in_credentials": oauth_setup.get("redirect_uris_in_credentials", []),
        "google_console_steps": oauth_setup.get("google_console_steps", []),
        "client_id_hint": _client_id_hint(gmail),
    }


def _client_id_hint(gmail: GmailService) -> str | None:
    """Show which OAuth client ID the app uses (for matching in Google Cloud)."""
    from utils.gmail_oauth import load_credentials_json

    creds = load_credentials_json(gmail.settings.gmail_credentials_path)
    if creds:
        for key in ("web", "installed"):
            block = creds.get(key)
            if isinstance(block, dict) and block.get("client_id"):
                return str(block["client_id"])
    return gmail.settings.google_client_id


@router.get("/auth")
def gmail_auth() -> dict:
    gmail = GmailService()
    try:
        url, state = gmail.get_auth_url()
        return {
            "auth_url": url,
            "redirect_uri": gmail.get_redirect_uri(),
            "state": state,
        }
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Gmail auth URL generation failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/callback")
def gmail_callback(
    code: str,
    state: str,
    db: Session = Depends(get_db_session),
) -> RedirectResponse:
    del db
    gmail = GmailService()
    try:
        gmail.handle_oauth_callback(code, state)
    except Exception as exc:
        logger.exception("Gmail OAuth callback failed")
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return RedirectResponse(url="http://localhost:5173/settings?gmail=connected")


@router.post("/sync")
def sync_gmail(
    max_results: int = 50,
    db: Session = Depends(get_db_session),
) -> dict:
    gmail = GmailService()
    if not gmail.is_authenticated:
        raise HTTPException(
            status_code=401,
            detail="Gmail not connected. Visit /api/gmail/auth first.",
        )

    try:
        incoming = gmail.fetch_leads_from_label(max_results=max_results)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Gmail sync failed")
        raise HTTPException(status_code=502, detail=f"Gmail sync failed: {exc}") from exc

    created = 0
    updated = 0
    for item in incoming:
        existing = db.scalar(
            select(Lead).where(Lead.gmail_message_id == item["gmail_message_id"])
        )
        if existing:
            existing.subject = item["subject"]
            existing.message_body = item["message_body"]
            if item.get("phone"):
                existing.phone = item["phone"]
            if item.get("company"):
                existing.company = item["company"]
            updated += 1
        else:
            db.add(
                Lead(
                    gmail_message_id=item["gmail_message_id"],
                    sender_name=item["sender_name"],
                    email=item["email"],
                    company=item.get("company"),
                    phone=item.get("phone"),
                    subject=item["subject"],
                    message_body=item["message_body"],
                    received_at=item.get("received_at"),
                    status="new",
                    consent_confirmed=True,
                )
            )
            created += 1

    db.commit()
    logger.info("Gmail sync: %s created, %s updated", created, updated)
    return {"created": created, "updated": updated, "total_fetched": len(incoming)}
