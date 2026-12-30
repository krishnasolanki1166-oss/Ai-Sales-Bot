from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.deps import get_db_session
from models.follow_up_task import FollowUpTask
from schemas.task import FollowUpTaskCreate, FollowUpTaskResponse, FollowUpTaskUpdate

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[FollowUpTaskResponse])
def list_tasks(
    status: str | None = None,
    lead_id: int | None = None,
    db: Session = Depends(get_db_session),
) -> list[FollowUpTaskResponse]:
    stmt = select(FollowUpTask)
    if status:
        stmt = stmt.where(FollowUpTask.status == status)
    if lead_id:
        stmt = stmt.where(FollowUpTask.lead_id == lead_id)
    tasks = db.scalars(stmt.order_by(FollowUpTask.due_at.asc().nullslast())).all()
    return [FollowUpTaskResponse.model_validate(t) for t in tasks]


@router.post("", response_model=FollowUpTaskResponse)
def create_task(
    payload: FollowUpTaskCreate,
    db: Session = Depends(get_db_session),
) -> FollowUpTaskResponse:
    task = FollowUpTask(**payload.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return FollowUpTaskResponse.model_validate(task)


@router.patch("/{task_id}", response_model=FollowUpTaskResponse)
def update_task(
    task_id: int,
    payload: FollowUpTaskUpdate,
    db: Session = Depends(get_db_session),
) -> FollowUpTaskResponse:
    task = db.get(FollowUpTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    data = payload.model_dump(exclude_unset=True)
    if data.get("status") == "completed" and not task.completed_at:
        task.completed_at = datetime.now(timezone.utc)
    for field, value in data.items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return FollowUpTaskResponse.model_validate(task)


@router.delete("/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db_session)) -> dict:
    task = db.get(FollowUpTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
    return {"deleted": True}
