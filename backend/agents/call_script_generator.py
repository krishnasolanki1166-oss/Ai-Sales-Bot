from __future__ import annotations

from typing import Any

from services.openrouter_client import OpenRouterClient


class CallScriptGenerator:
    def __init__(self, llm: OpenRouterClient | None = None):
        self.llm = llm or OpenRouterClient()

    def generate(
        self,
        business: str,
        lead: dict[str, Any],
        persona: dict[str, str],
    ) -> str:
        script = self._generate_with_ai(business, lead, persona)
        if script:
            return script
        return self._fallback_script(business, lead, persona)

    def _generate_with_ai(
        self,
        business: str,
        lead: dict[str, Any],
        persona: dict[str, str],
    ) -> str | None:
        if not self.llm.available:
            return None

        prompt = f"""Write a personalized outbound phone call script for "{business}".

Sales persona:
- Name: {persona.get('name')}
- Role: {persona.get('role')}
- Style: {persona.get('style')}

Lead to call:
- Source: {lead.get('source')}
- Title: {lead.get('title')}
- Details: {lead.get('content')}
- Intent score: {lead.get('score')}/100
- Metadata: {lead.get('metadata')}

Include:
1. Warm opening (use persona name)
2. Reference to their specific situation from the lead
3. 2-3 discovery questions
4. Value proposition tied to {business}
5. Soft close for a 15-minute consultation

Output plain text suitable to read on a live call. No markdown headings.
"""
        return self.llm.chat(
            prompt,
            system="You write natural, compliant, conversational sales call scripts.",
        )

    def _fallback_script(
        self,
        business: str,
        lead: dict[str, Any],
        persona: dict[str, str],
    ) -> str:
        name = persona.get("name", "Alex")
        role = persona.get("role", "Advisor")
        title = lead.get("title", "your home search")
        source = lead.get("source", "online")

        return f"""Hi, this is {name}, a {role} specializing in {business}.

I noticed your activity on {source} about "{title}" and wanted to reach out personally.

It sounds like you're actively exploring your options, and many buyers in your position have questions about monthly payments, down payment paths, and getting pre-approved without slowing down their search.

Would it be helpful if I walked you through what buyers with similar goals are doing this week?

If yes, I'd love to schedule a quick 15-minute call to understand your timeline and see whether we can simplify your {business} process.

Does tomorrow afternoon or Thursday morning work better for you?"""
