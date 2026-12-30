from pydantic import BaseModel


class AnalyticsResponse(BaseModel):
    total_leads: int
    leads_with_phone: int
    leads_by_status: dict[str, int]
    emails_sent: int
    drafts_pending: int
    calls_logged: int
    tasks_open: int
    tasks_completed: int
    conversion_rate: float
