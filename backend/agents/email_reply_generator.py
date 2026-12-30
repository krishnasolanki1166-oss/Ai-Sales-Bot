from __future__ import annotations

import logging
from typing import Any

from config import get_settings
from services.openrouter_client import OpenRouterClient

logger = logging.getLogger(__name__)


class EmailReplyGenerator:
    """Drafts personalized email replies and follow-ups for consent-based leads."""

    def __init__(self, llm: OpenRouterClient | None = None) -> None:
        self.llm = llm or OpenRouterClient()
        self.settings = get_settings()

    def generate_reply(
        self,
        lead: dict[str, Any],
        *,
        draft_type: str = "reply",
        instructions: str | None = None,
    ) -> dict[str, str]:
        business = self.settings.business_context
        prompt = self._build_prompt(lead, business, draft_type, instructions)
        result = self.llm.chat_json(
            prompt,
            system=(
                "You write professional, warm sales follow-up emails. "
                "Only respond to people who already reached out. "
                "Never be pushy. Return JSON with keys: subject, body."
            ),
        )
        if result and result.get("subject") and result.get("body"):
            return {"subject": str(result["subject"]), "body": str(result["body"])}

        logger.warning("AI draft failed, using template fallback for lead %s", lead.get("id"))
        return self._fallback(lead, business, draft_type)

    def _build_prompt(
        self,
        lead: dict[str, Any],
        business: str,
        draft_type: str,
        instructions: str | None,
    ) -> str:
        extra = f"\nAdditional instructions: {instructions}" if instructions else ""
        kind = "follow-up" if draft_type == "follow_up" else "reply to their inbound message"

        return f"""Draft a {kind} email for a {business} sales rep.

Lead (they contacted us first — consent implied):
- Name: {lead.get('sender_name')}
- Email: {lead.get('email')}
- Company: {lead.get('company') or 'Unknown'}
- Subject: {lead.get('subject')}
- Their message:
{lead.get('message_body', '')[:3000]}
{extra}

Return ONLY JSON: {{"subject": "...", "body": "..."}}
Keep under 200 words. Include a clear next step (call or reply). Sign off as the sales team.
"""

    def _fallback(
        self, lead: dict[str, Any], business: str, draft_type: str
    ) -> dict[str, str]:
        name = lead.get("sender_name") or "there"
        if draft_type == "follow_up":
            subject = f"Following up on your {business} inquiry"
            body = (
                f"Hi {name},\n\n"
                f"I wanted to follow up on your recent message about {business}. "
                "Are you still looking for guidance? I'm happy to answer questions "
                "or schedule a quick call at your convenience.\n\n"
                "Best regards,\nGhost Operator Team"
            )
        else:
            subject = f"Re: {lead.get('subject', 'Your inquiry')}"
            body = (
                f"Hi {name},\n\n"
                f"Thank you for reaching out about {business}. "
                "I've reviewed your message and would love to help you with next steps.\n\n"
                "Would a brief 15-minute call this week work for you?\n\n"
                "Best regards,\nGhost Operator Team"
            )
        return {"subject": subject, "body": body}
