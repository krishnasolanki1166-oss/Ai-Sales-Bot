from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from agents.lead_finder import LeadFinder
from api.deps import get_db_session
from schemas.outreach import WireOutreachRequest, WireOutreachResponse
from services.outreach_pipeline import OutreachPipeline

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/outreach", tags=["outreach"])


@router.get("/marketplaces")
def list_marketplaces() -> dict:
    """All Wire marketplaces used for lead generation."""
    marketplaces = LeadFinder.list_marketplaces()
    return {
        "marketplaces": marketplaces,
        "wire_actions": {
            "IndiaMART": ["idm_search", "idm_supplier_profile"],
            "Back Market Italy": ["backmarket_resale_prices"],
            "Swappie": ["swappie_resale_prices", "swappie_trade_in_prices"],
            "Recommerce": ["recommerce_trade_in_search", "recommerce_trade_in_prices"],
        },
    }


@router.post("/wire/run", response_model=WireOutreachResponse)
def run_wire_outreach(
    payload: WireOutreachRequest,
    db: Session = Depends(get_db_session),
) -> WireOutreachResponse:
    """
    1. Find leads via Wire (Reddit + Zillow)
    2. Score 0-100, highest first
    3. Analyze each lead's needs
    4. Auto-send personalized emails (highest score first) when email is available
    """
    business = payload.business.strip()
    pipeline = OutreachPipeline()

    try:
        result = pipeline.run(
            db,
            business,
            auto_send=payload.auto_send,
            min_score=payload.min_score,
            max_leads=payload.max_leads,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Wire outreach pipeline failed")
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return WireOutreachResponse(**result)


@router.post("/wire/send-queued")
def send_queued_wire_emails(
    db: Session = Depends(get_db_session),
    min_score: int = 50,
    limit: int = 20,
) -> dict:
    """Send emails for wire leads marked ready_to_send, highest score first."""
    from sqlalchemy import select

    from models.lead import Lead

    pipeline = OutreachPipeline()
    if not pipeline.gmail.is_authenticated:
        raise HTTPException(status_code=400, detail="Gmail not connected")

    rows = db.scalars(
        select(Lead)
        .where(
            Lead.lead_origin == "wire",
            Lead.outreach_status == "ready_to_send",
            Lead.email != "",
        )
        .order_by(Lead.score.desc())
        .limit(limit)
    ).all()

    sent = 0
    errors: list[str] = []
    for lead_row in rows:
        if lead_row.score < min_score:
            continue
        try:
            item = {
                "source": lead_row.source_channel,
                "title": lead_row.subject,
                "content": lead_row.message_body,
                "score": lead_row.score,
            }
            if not lead_row.intent_needs:
                lead_row.intent_needs = pipeline.needs_analyzer.analyze(
                    item, pipeline.settings.business_context
                )
            pipeline._send_to_lead(
                db, lead_row, item, pipeline.settings.business_context
            )
            sent += 1
        except Exception as exc:
            errors.append(f"Lead {lead_row.id}: {exc}")

    db.commit()
    return {"sent": sent, "errors": errors}
