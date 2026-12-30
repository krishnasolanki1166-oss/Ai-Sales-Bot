from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class EmailDraftCreate(BaseModel):
    draft_type: Literal["reply", "follow_up"] = "reply"
    instructions: str | None = Field(
        None, description="Optional guidance for the AI draft"
    )


class EmailDraftUpdate(BaseModel):
    subject: str | None = None
    body: str | None = None


class EmailDraftResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_id: int
    subject: str
    body: str
    draft_type: str
    status: str
    created_at: datetime
    sent_at: datetime | None = None
