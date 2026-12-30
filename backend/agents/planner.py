from __future__ import annotations

from typing import Any

from agents.call_script_generator import CallScriptGenerator
from agents.lead_finder import LeadFinder
from agents.lead_scorer import LeadScorer
from agents.persona_generator import PersonaGenerator


class Planner:
    def __init__(self):
        self.lead_finder = LeadFinder()
        self.lead_scorer = LeadScorer()
        self.persona_generator = PersonaGenerator()
        self.call_script_generator = CallScriptGenerator()

    def process(self, business: str) -> dict[str, Any]:
        raw_leads = self.lead_finder.find(business)

        if not raw_leads:
            return {
                "business": business,
                "leads": [],
                "sales_persona": self.persona_generator.generate(business),
                "call_script": (
                    "No intent signals were found from Wire sources at this time. "
                    "Retry shortly — Reddit or Zillow jobs may be temporarily unavailable."
                ),
            }

        scored_leads = self.lead_scorer.score_all(raw_leads, business)
        top_lead = scored_leads[0]

        persona = self.persona_generator.generate(business, top_lead)
        call_script = self.call_script_generator.generate(business, top_lead, persona)

        return {
            "business": business,
            "leads": [
                {
                    "source": lead["source"],
                    "title": lead["title"],
                    "score": lead["score"],
                }
                for lead in scored_leads
            ],
            "sales_persona": persona,
            "call_script": call_script,
        }
