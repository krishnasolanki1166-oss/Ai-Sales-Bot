from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CallScriptResponse(BaseModel):
    script: str
    lead_id: int


class CallLogCreate(BaseModel):
    outcome: str = Field(
        ...,
        examples=["connected", "voicemail", "no_answer", "callback_scheduled"],
    )
    notes: str = ""
    script: str | None = None


class CallLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_id: int
    outcome: str
    notes: str
    script: str | None
    user_initiated: bool
    called_at: datetime
