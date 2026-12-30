from __future__ import annotations

from typing import Any

from config import get_settings
from services.openrouter_client import OpenRouterClient


class OutreachCallScriptGenerator:
    """Generates call scripts for inbound Gmail leads (user-initiated calls only)."""

    def __init__(self, llm: OpenRouterClient | None = None) -> None:
        self.llm = llm or OpenRouterClient()
        self.settings = get_settings()

    def generate(self, lead: dict[str, Any]) -> str:
        business = self.settings.business_context
        prompt = f"""Write a phone call script for an inbound lead who already emailed us about {business}.
The rep is calling because the lead expressed interest — not cold outreach.

Lead:
- Name: {lead.get('sender_name')}
- Company: {lead.get('company')}
- Subject: {lead.get('subject')}
- Message excerpt: {(lead.get('message_body') or '')[:1500]}

Include: warm opening referencing their email, 2 discovery questions, value prop, soft close.
Plain text, no markdown. Under 250 words.
"""
        script = self.llm.chat(
            prompt,
            system="You write compliant, conversational inbound sales call scripts.",
        )
        if script:
            return script.strip()
        return self._fallback(lead, business)

    def _fallback(self, lead: dict[str, Any], business: str) -> str:
        name = lead.get("sender_name") or "there"
        return f"""Hi {name}, this is Alex from our {business} team.

I'm calling because you recently emailed us about "{lead.get('subject', 'your inquiry')}".
I wanted to personally make sure you got the answers you need.

Could you share a bit about your timeline and what's most important to you right now?

Based on what you shared, we can walk through options that fit your situation — no pressure.

Would it help to schedule a quick 15-minute follow-up, or would you prefer I send details by email?"""
