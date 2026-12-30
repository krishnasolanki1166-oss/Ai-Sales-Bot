from __future__ import annotations

import re
from typing import Any

from services.openrouter_client import OpenRouterClient

INTENT_KEYWORDS = [
    "mortgage",
    "home loan",
    "pre-approval",
    "preapproval",
    "refinance",
    "down payment",
    "first home",
    "first-time",
    "first time",
    "buying a house",
    "buying house",
    "closing",
    "rate",
    "lender",
    "fha",
    "va loan",
]

URGENCY_KEYWORDS = [
    "asap",
    "urgent",
    "soon",
    "this week",
    "this month",
    "need help",
    "stressed",
    "overwhelmed",
    "deadline",
]


class LeadScorer:
    def __init__(self, llm: OpenRouterClient | None = None):
        self.llm = llm or OpenRouterClient()

    def score_all(
        self,
        leads: list[dict[str, Any]],
        business: str,
        *,
        use_ai: bool = True,
    ) -> list[dict[str, Any]]:
        scored = []
        for lead in leads:
            if use_ai:
                score = self._score_lead(lead, business)
            else:
                score = self._rule_score(lead)
            scored.append({**lead, "score": score})
        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored

    def _score_lead(self, lead: dict[str, Any], business: str) -> int:
        ai_score = self._ai_score(lead, business)
        if ai_score is not None:
            return ai_score
        return self._rule_score(lead)

    def _ai_score(self, lead: dict[str, Any], business: str) -> int | None:
        if not self.llm.available:
            return None

        prompt = f"""Score this sales lead from 0-100 for "{business}" intent.
Consider mortgage/home-buying signals, urgency, and purchase readiness.
Return ONLY JSON: {{"score": <integer 0-100>}}

Lead:
Source: {lead.get('source')}
Title: {lead.get('title')}
Content: {lead.get('content')}
Metadata: {lead.get('metadata')}
"""
        result = self.llm.chat_json(prompt)
        if not result:
            return None
        try:
            value = int(result.get("score", 0))
            return max(0, min(100, value))
        except (TypeError, ValueError):
            return None

    def _rule_score(self, lead: dict[str, Any]) -> int:
        text = f"{lead.get('title', '')} {lead.get('content', '')}".lower()
        score = 35

        for keyword in INTENT_KEYWORDS:
            if keyword in text:
                score += 8

        for keyword in URGENCY_KEYWORDS:
            if keyword in text:
                score += 6

        source = lead.get("source", "")
        metadata = lead.get("metadata") or {}

        if source == "Reddit":
            upvotes = _as_int(metadata.get("score"))
            comments = _as_int(metadata.get("num_comments"))
            if upvotes >= 10:
                score += 8
            if comments >= 5:
                score += 7
            if re.search(r"\?", text):
                score += 5

        if source == "Zillow":
            days = _as_int(metadata.get("days_on_zillow"))
            price = metadata.get("price")
            if days is not None and days <= 7:
                score += 12
            elif days is not None and days <= 14:
                score += 6
            if isinstance(price, (int, float)) and 200_000 <= price <= 900_000:
                score += 8

        if source == "IndiaMART":
            score += 15
            if lead.get("phone"):
                score += 20
            if lead.get("email"):
                score += 10
            if metadata.get("gst_verified"):
                score += 5

        if source in ("Back Market", "Swappie", "Recommerce"):
            score += 10
            if lead.get("phone"):
                score += 15
            if lead.get("email"):
                score += 10

        return max(0, min(100, score))


def _as_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
