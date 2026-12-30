from pydantic import BaseModel, Field


class WireOutreachRequest(BaseModel):
    business: str = Field(..., min_length=1, examples=["Home Loans"])
    auto_send: bool = True
    min_score: int = Field(50, ge=0, le=100)
    max_leads: int = Field(30, ge=1, le=100)


class WireOutreachLeadResult(BaseModel):
    id: int
    source: str | None = None
    title: str | None = None
    score: int = 0
    email: str | None = None
    phone: str | None = None
    outreach_status: str = "new"
    error: str | None = None


class WireOutreachResponse(BaseModel):
    business: str
    found: int
    saved: int
    emailed: int
    skipped_no_email: int = 0
    skipped_no_contact: int = 0
    with_phone: int = 0
    below_min_score: int
    auto_send: bool
    min_score: int
    leads: list[WireOutreachLeadResult]
