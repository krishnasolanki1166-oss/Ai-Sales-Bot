from __future__ import annotations

from typing import Any

from services.openrouter_client import OpenRouterClient

DEFAULT_PERSONAS = {
    "home loans": {
        "name": "Sarah Mitchell",
        "role": "Mortgage Advisor",
        "style": "Consultative",
    },
    "mortgage": {
        "name": "Sarah Mitchell",
        "role": "Mortgage Advisor",
        "style": "Consultative",
    },
    "real estate": {
        "name": "Marcus Chen",
        "role": "Home Financing Specialist",
        "style": "Empathetic",
    },
}


class PersonaGenerator:
    def __init__(self, llm: OpenRouterClient | None = None):
        self.llm = llm or OpenRouterClient()

    def generate(self, business: str, top_lead: dict[str, Any] | None = None) -> dict[str, str]:
        ai_persona = self._generate_with_ai(business, top_lead)
        if ai_persona:
            return ai_persona
        return self._fallback_persona(business)

    def _generate_with_ai(
        self,
        business: str,
        top_lead: dict[str, Any] | None,
    ) -> dict[str, str] | None:
        if not self.llm.available:
            return None

        lead_context = ""
        if top_lead:
            lead_context = (
                f"\nTop lead: {top_lead.get('title')} "
                f"(source: {top_lead.get('source')}, score: {top_lead.get('score')})"
            )

        prompt = f"""Create an AI sales persona for a "{business}" outbound calling agent.
{lead_context}

Return ONLY JSON with keys: name, role, style.
Example: {{"name": "Sarah", "role": "Mortgage Advisor", "style": "Consultative"}}
"""
        result = self.llm.chat_json(
            prompt,
            system="You create concise B2C sales personas for voice outreach.",
        )
        if not result:
            return None

        persona = {
            "name": str(result.get("name", "")).strip(),
            "role": str(result.get("role", "")).strip(),
            "style": str(result.get("style", "")).strip(),
        }
        if all(persona.values()):
            return persona
        return None

    def _fallback_persona(self, business: str) -> dict[str, str]:
        key = business.strip().lower()
        if key in DEFAULT_PERSONAS:
            return DEFAULT_PERSONAS[key]

        for pattern, persona in DEFAULT_PERSONAS.items():
            if pattern in key:
                return persona

        return {
            "name": "Alex Rivera",
            "role": f"{business} Specialist",
            "style": "Consultative",
        }
