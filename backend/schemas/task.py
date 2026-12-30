from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FollowUpTaskCreate(BaseModel):
    lead_id: int | None = None
    title: str
    description: str = ""
    due_at: datetime | None = None
    priority: str = "medium"


class FollowUpTaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    due_at: datetime | None = None
    status: str | None = None
    priority: str | None = None


class FollowUpTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_id: int | None
    title: str
    description: str
    due_at: datetime | None
    status: str
    priority: str
    created_at: datetime
    completed_at: datetime | None = None
