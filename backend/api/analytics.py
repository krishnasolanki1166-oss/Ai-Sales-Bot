from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.deps import get_db_session
from models.call_log import CallLog
from models.email_draft import EmailDraft
from models.follow_up_task import FollowUpTask
from models.lead import Lead
from schemas.analytics import AnalyticsResponse

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("", response_model=AnalyticsResponse)
def get_analytics(db: Session = Depends(get_db_session)) -> AnalyticsResponse:
    total_leads = db.scalar(select(func.count()).select_from(Lead)) or 0
    leads_with_phone = (
        db.scalar(
            select(func.count()).select_from(Lead).where(
                Lead.phone.isnot(None), Lead.phone != ""
            )
        )
        or 0
    )

    status_rows = db.execute(
        select(Lead.status, func.count()).group_by(Lead.status)
    ).all()
    leads_by_status = {row[0]: row[1] for row in status_rows}

    emails_sent = (
        db.scalar(
            select(func.count()).select_from(EmailDraft).where(EmailDraft.status == "sent")
        )
        or 0
    )
    drafts_pending = (
        db.scalar(
            select(func.count())
            .select_from(EmailDraft)
            .where(EmailDraft.status == "pending_review")
        )
        or 0
    )
    calls_logged = db.scalar(select(func.count()).select_from(CallLog)) or 0
    tasks_open = (
        db.scalar(
            select(func.count())
            .select_from(FollowUpTask)
            .where(FollowUpTask.status == "open")
        )
        or 0
    )
    tasks_completed = (
        db.scalar(
            select(func.count())
            .select_from(FollowUpTask)
            .where(FollowUpTask.status == "completed")
        )
        or 0
    )

    engaged = leads_by_status.get("engaged", 0) + leads_by_status.get("contacted", 0)
    conversion_rate = (engaged / total_leads * 100) if total_leads else 0.0

    return AnalyticsResponse(
        total_leads=total_leads,
        leads_with_phone=leads_with_phone,
        leads_by_status=leads_by_status,
        emails_sent=emails_sent,
        drafts_pending=drafts_pending,
        calls_logged=calls_logged,
        tasks_open=tasks_open,
        tasks_completed=tasks_completed,
        conversion_rate=round(conversion_rate, 1),
    )
