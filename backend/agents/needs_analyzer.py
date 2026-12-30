from __future__ import annotations

import logging
from typing import Any

from config import get_settings
from services.openrouter_client import OpenRouterClient

logger = logging.getLogger(__name__)


class NeedsAnalyzer:
    def analyze(self, lead: dict[str, Any], business: str) -> str:
        llm = OpenRouterClient()
        if llm.available:
            prompt = f"""Analyze this {business} lead's needs in 2-3 short sentences.
What are they looking for? What's their urgency? What offer would help most?

Source: {lead.get('source')}
Title: {lead.get('title')}
Content: {(lead.get('content') or '')[:2500]}
"""
            result = llm.chat(prompt, system="You extract buyer intent for sales outreach.")
            if result:
                return result.strip()

        text = f"{lead.get('title', '')} {lead.get('content', '')}".lower()
        needs = []
        if "first home" in text or "first-time" in text:
            needs.append("First-time buyer guidance")
        if "mortgage" in text or "loan" in text:
            needs.append("Mortgage / financing options")
        if "refinance" in text:
            needs.append("Refinancing")
        if lead.get("source") == "Zillow":
            needs.append("Active home search — listing interest")
        if not needs:
            needs.append(f"General {business} inquiry")
        return "; ".join(needs)
