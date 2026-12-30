from __future__ import annotations

import logging
from typing import Any

from config import get_settings
from services.openrouter_client import OpenRouterClient

logger = logging.getLogger(__name__)


class LeadSummarizer:
    def __init__(self, llm: OpenRouterClient | None = None) -> None:
        self.llm = llm or OpenRouterClient()
        self.settings = get_settings()

    def summarize(self, lead: dict[str, Any]) -> str:
        prompt = f"""Summarize this inbound sales lead in 3-4 bullet points for a CRM dashboard.
Focus on: intent, urgency, key needs, and recommended next action.
Business context: {self.settings.business_context}

Lead:
Name: {lead.get('sender_name')}
Email: {lead.get('email')}
Company: {lead.get('company')}
Phone: {lead.get('phone')}
Subject: {lead.get('subject')}
Message:
{lead.get('message_body', '')[:4000]}
"""
        summary = self.llm.chat(prompt, system="You write concise CRM lead summaries.")
        if summary:
            return summary.strip()

        return self._fallback(lead)

    def _fallback(self, lead: dict[str, Any]) -> str:
        name = lead.get("sender_name") or lead.get("email")
        return (
            f"• Inbound lead: {name}\n"
            f"• Subject: {lead.get('subject', 'N/A')}\n"
            f"• Company: {lead.get('company') or 'Not provided'}\n"
            f"• Next step: Review message and send a personalized reply."
        )
