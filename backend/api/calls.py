from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from agents.outreach_call_script import OutreachCallScriptGenerator
from api.deps import get_db_session
from models.call_log import CallLog
from models.lead import Lead
from schemas.call import CallLogCreate, CallLogResponse, CallScriptResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["calls"])


def _lead_dict(lead: Lead) -> dict:
    return {
        "id": lead.id,
        "sender_name": lead.sender_name,
        "email": lead.email,
        "company": lead.company,
        "subject": lead.subject,
        "message_body": lead.message_body,
        "phone": lead.phone,
    }


@router.get("/leads/{lead_id}/calls", response_model=list[CallLogResponse])
def list_calls(lead_id: int, db: Session = Depends(get_db_session)) -> list[CallLogResponse]:
    if not db.get(Lead, lead_id):
        raise HTTPException(status_code=404, detail="Lead not found")
    logs = db.scalars(
        select(CallLog).where(CallLog.lead_id == lead_id).order_by(CallLog.called_at.desc())
    ).all()
    return [CallLogResponse.model_validate(log) for log in logs]


@router.post("/leads/{lead_id}/calls/script", response_model=CallScriptResponse)
def generate_call_script(
    lead_id: int, db: Session = Depends(get_db_session)
) -> CallScriptResponse:
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    if not lead.phone:
        raise HTTPException(status_code=400, detail="Lead has no phone number on file")

    generator = OutreachCallScriptGenerator()
    script = generator.generate(_lead_dict(lead))
    return CallScriptResponse(script=script, lead_id=lead_id)


@router.post("/leads/{lead_id}/calls", response_model=CallLogResponse)
def log_call(
    lead_id: int,
    payload: CallLogCreate,
    db: Session = Depends(get_db_session),
) -> CallLogResponse:
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    log = CallLog(
        lead_id=lead_id,
        outcome=payload.outcome,
        notes=payload.notes,
        script=payload.script,
        user_initiated=True,
    )
    db.add(log)
    if payload.outcome in ("connected", "callback_scheduled"):
        lead.status = "engaged"
    db.commit()
    db.refresh(log)
    logger.info("Call logged for lead %s: %s", lead_id, payload.outcome)
    return CallLogResponse.model_validate(log)
