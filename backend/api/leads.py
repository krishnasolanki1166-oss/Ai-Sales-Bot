from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from agents.lead_summarizer import LeadSummarizer
from api.deps import get_db_session
from models.lead import Lead
from schemas.lead import LeadListResponse, LeadResponse, LeadUpdate

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/leads", tags=["leads"])


def _has_email_clause():
    return Lead.email.isnot(None), Lead.email != "", Lead.email.contains("@")


@router.get("", response_model=LeadListResponse)
def list_leads(
    status: str | None = None,
    origin: str | None = None,
    has_phone: bool | None = None,
    has_email: bool | None = None,
    search: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db_session),
) -> LeadListResponse:
    stmt = select(Lead)
    stmt = stmt.order_by(Lead.score.desc(), Lead.created_at.desc())
    if status:
        stmt = stmt.where(Lead.status == status)
    if origin:
        stmt = stmt.where(Lead.lead_origin == origin)
    if has_phone is True:
        stmt = stmt.where(Lead.phone.isnot(None), Lead.phone != "")
    if has_email is True:
        stmt = stmt.where(*_has_email_clause())
    if search:
        pattern = f"%{search}%"
        stmt = stmt.where(
            Lead.sender_name.ilike(pattern)
            | Lead.email.ilike(pattern)
            | Lead.company.ilike(pattern)
            | Lead.subject.ilike(pattern)
        )
    count_stmt = select(func.count()).select_from(Lead)
    if status:
        count_stmt = count_stmt.where(Lead.status == status)
    if origin:
        count_stmt = count_stmt.where(Lead.lead_origin == origin)
    if has_phone is True:
        count_stmt = count_stmt.where(Lead.phone.isnot(None), Lead.phone != "")
    if has_email is True:
        count_stmt = count_stmt.where(*_has_email_clause())
    if search:
        pattern = f"%{search}%"
        count_stmt = count_stmt.where(
            Lead.sender_name.ilike(pattern)
            | Lead.email.ilike(pattern)
            | Lead.company.ilike(pattern)
            | Lead.subject.ilike(pattern)
        )
    total = db.scalar(count_stmt) or 0
    leads = db.scalars(stmt.offset(skip).limit(limit)).all()
    return LeadListResponse(
        items=[_to_lead_response(l) for l in leads],
        total=total,
    )


def _to_lead_response(lead: Lead) -> LeadResponse:
    data = LeadResponse.model_validate(lead)
    wire_id = lead.wire_external_id or ""
    data.is_test_lead = wire_id.startswith("test:")
    return data


def _lead_to_dict(lead: Lead) -> dict:
    return {
        "id": lead.id,
        "sender_name": lead.sender_name,
        "email": lead.email,
        "company": lead.company,
        "phone": lead.phone,
        "subject": lead.subject,
        "message_body": lead.message_body,
        "status": lead.status,
        "ai_summary": lead.ai_summary,
        "consent_confirmed": lead.consent_confirmed,
        "gmail_message_id": lead.gmail_message_id,
        "received_at": lead.received_at,
        "created_at": lead.created_at,
        "updated_at": lead.updated_at,
    }


@router.get("/{lead_id}", response_model=LeadResponse)
def get_lead(lead_id: int, db: Session = Depends(get_db_session)) -> LeadResponse:
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return _to_lead_response(lead)


@router.patch("/{lead_id}", response_model=LeadResponse)
def update_lead(
    lead_id: int,
    payload: LeadUpdate,
    db: Session = Depends(get_db_session),
) -> LeadResponse:
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(lead, field, value)
    db.commit()
    db.refresh(lead)
    return _to_lead_response(lead)


@router.post("/{lead_id}/summarize", response_model=LeadResponse)
def summarize_lead(lead_id: int, db: Session = Depends(get_db_session)) -> LeadResponse:
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    summarizer = LeadSummarizer()
    lead.ai_summary = summarizer.summarize(_lead_to_dict(lead))
    db.commit()
    db.refresh(lead)
    logger.info("Generated AI summary for lead %s", lead_id)
    return _to_lead_response(lead)
