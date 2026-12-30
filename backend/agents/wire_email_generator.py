from __future__ import annotations

import logging
from typing import Any

from config import get_settings
from services.openrouter_client import OpenRouterClient

logger = logging.getLogger(__name__)


class WireEmailGenerator:
    """Personalized outbound emails for Wire-sourced intent leads."""

    def __init__(self, llm: OpenRouterClient | None = None) -> None:
        self.llm = llm or OpenRouterClient()
        self.settings = get_settings()

    def generate(self, lead: dict[str, Any], needs: str, business: str) -> dict[str, str]:
        result = self.llm.chat_json(
            self._prompt(lead, needs, business),
            system=(
                "You write helpful, personalized sales emails based on public intent signals. "
                "Be specific to their situation. Not spammy. Return JSON: subject, body."
            ),
        )
        if result and result.get("subject") and result.get("body"):
            return {"subject": str(result["subject"]), "body": str(result["body"])}
        return self._fallback(lead, needs, business)

    def _prompt(self, lead: dict[str, Any], needs: str, business: str) -> str:
        name = lead.get("sender_name") or "there"
        return f"""Write a personalized outreach email for {business}.

Recipient: {name} ({lead.get('email')})
Their situation (from {lead.get('source')}):
Title: {lead.get('title')}
Details: {(lead.get('content') or '')[:2000]}
Identified needs: {needs}
Lead score: {lead.get('score')}/100

Reference their specific situation naturally. Offer a clear next step (short call).
Under 180 words. Return ONLY JSON: {{"subject": "...", "body": "..."}}
"""

    def _fallback(self, lead: dict[str, Any], needs: str, business: str) -> dict[str, str]:
        name = lead.get("sender_name") or "there"
        subject = f"Help with your {business} goals — {lead.get('title', '')[:50]}"
        body = (
            f"Hi {name},\n\n"
            f"I noticed your interest related to {lead.get('title', business)}. "
            f"Based on what you shared, it sounds like you could use support with: {needs}.\n\n"
            f"We specialize in {business} and help people in similar situations every week. "
            "Would you be open to a quick 15-minute call to explore options?\n\n"
            "Best regards,\nGhost Operator Team"
        )
        return {"subject": subject, "body": body}
