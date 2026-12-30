from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from agents.email_reply_generator import EmailReplyGenerator
from api.deps import get_db_session
from models.email_draft import EmailDraft
from models.lead import Lead
from schemas.email import EmailDraftCreate, EmailDraftResponse, EmailDraftUpdate
from services.gmail_service import GmailService

logger = logging.getLogger(__name__)
router = APIRouter(tags=["emails"])


def _lead_dict(lead: Lead) -> dict:
    return {
        "id": lead.id,
        "sender_name": lead.sender_name,
        "email": lead.email,
        "company": lead.company,
        "phone": lead.phone,
        "subject": lead.subject,
        "message_body": lead.message_body,
    }


@router.get("/leads/{lead_id}/emails/drafts", response_model=list[EmailDraftResponse])
def list_drafts(lead_id: int, db: Session = Depends(get_db_session)) -> list[EmailDraftResponse]:
    if not db.get(Lead, lead_id):
        raise HTTPException(status_code=404, detail="Lead not found")
    drafts = db.scalars(
        select(EmailDraft)
        .where(EmailDraft.lead_id == lead_id)
        .order_by(EmailDraft.created_at.desc())
    ).all()
    return [EmailDraftResponse.model_validate(d) for d in drafts]


@router.post("/leads/{lead_id}/emails/draft", response_model=EmailDraftResponse)
def create_draft(
    lead_id: int,
    payload: EmailDraftCreate,
    db: Session = Depends(get_db_session),
) -> EmailDraftResponse:
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    if not lead.consent_confirmed:
        raise HTTPException(
            status_code=403,
            detail="Lead has not confirmed consent for outreach.",
        )

    generator = EmailReplyGenerator()
    content = generator.generate_reply(
        _lead_dict(lead),
        draft_type=payload.draft_type,
        instructions=payload.instructions,
    )
    draft = EmailDraft(
        lead_id=lead_id,
        subject=content["subject"],
        body=content["body"],
        draft_type=payload.draft_type,
        status="pending_review",
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return EmailDraftResponse.model_validate(draft)


@router.patch("/emails/drafts/{draft_id}", response_model=EmailDraftResponse)
def update_draft(
    draft_id: int,
    payload: EmailDraftUpdate,
    db: Session = Depends(get_db_session),
) -> EmailDraftResponse:
    draft = db.get(EmailDraft, draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")
    if draft.status == "sent":
        raise HTTPException(status_code=400, detail="Cannot edit a sent draft")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(draft, field, value)
    db.commit()
    db.refresh(draft)
    return EmailDraftResponse.model_validate(draft)


@router.post("/emails/drafts/{draft_id}/send", response_model=EmailDraftResponse)
def send_draft(draft_id: int, db: Session = Depends(get_db_session)) -> EmailDraftResponse:
    draft = db.get(EmailDraft, draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")
    if draft.status == "sent":
        raise HTTPException(status_code=400, detail="Draft already sent")

    lead = db.get(Lead, draft.lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    if not lead.consent_confirmed:
        raise HTTPException(status_code=403, detail="Consent required before sending")

    gmail = GmailService()
    if not gmail.is_authenticated:
        raise HTTPException(status_code=401, detail="Gmail not connected")

    try:
        gmail.send_email(lead.email, draft.subject, draft.body)
    except Exception as exc:
        logger.exception("Failed to send email for draft %s", draft_id)
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    draft.status = "sent"
    draft.sent_at = datetime.now(timezone.utc)
    lead.status = "contacted"
    db.commit()
    db.refresh(draft)
    logger.info("User approved send: draft %s to %s", draft_id, lead.email)
    return EmailDraftResponse.model_validate(draft)
