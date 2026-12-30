from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LeadBase(BaseModel):
    sender_name: str = ""
    email: str
    company: str | None = None
    phone: str | None = None
    subject: str = ""
    message_body: str = ""
    status: str = "new"


class LeadUpdate(BaseModel):
    sender_name: str | None = None
    email: str | None = None
    company: str | None = None
    phone: str | None = None
    status: str | None = None
    consent_confirmed: bool | None = None


class LeadResponse(LeadBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    gmail_message_id: str | None = None
    wire_external_id: str | None = None
    is_test_lead: bool = False
    lead_origin: str = "gmail"
    source_channel: str | None = None
    score: int = 0
    intent_needs: str | None = None
    outreach_status: str = "new"
    ai_summary: str | None = None
    consent_confirmed: bool = True
    received_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class LeadListResponse(BaseModel):
    items: list[LeadResponse]
    total: int
