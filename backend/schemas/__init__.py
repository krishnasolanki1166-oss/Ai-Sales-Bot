from schemas.call import CallLogCreate, CallLogResponse, CallScriptResponse
from schemas.email import EmailDraftCreate, EmailDraftResponse, EmailDraftUpdate
from schemas.lead import LeadListResponse, LeadResponse, LeadUpdate
from schemas.task import FollowUpTaskCreate, FollowUpTaskResponse, FollowUpTaskUpdate
from schemas.analytics import AnalyticsResponse

__all__ = [
    "LeadResponse",
    "LeadListResponse",
    "LeadUpdate",
    "EmailDraftCreate",
    "EmailDraftResponse",
    "EmailDraftUpdate",
    "CallLogCreate",
    "CallLogResponse",
    "CallScriptResponse",
    "FollowUpTaskCreate",
    "FollowUpTaskResponse",
    "FollowUpTaskUpdate",
    "AnalyticsResponse",
]
