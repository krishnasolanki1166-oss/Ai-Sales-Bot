"""Seed fixed test leads for local development and demos."""

from __future__ import annotations

import json
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.lead import Lead

logger = logging.getLogger(__name__)

TEST_LEADS: list[dict] = [
    {
        "wire_external_id": "test:aayush-sharma",
        "lead_origin": "wire",
        "source_channel": "IndiaMART",
        "sender_name": "Aayush Sharma",
        "email": "456aayushsharma@gmail.com",
        "phone": "8384001631",
        "company": "Aayush Sharma",
        "subject": "Buying iPhone — previous device stolen",
        "message_body": (
            "Hi, I'm Aayush Sharma. My previous iPhone was stolen and I need to "
            "buy a replacement soon. Interested in refurbished options in New Delhi."
        ),
        "score": 100,
        "intent_needs": "Buying iPhone urgently — previous phone stolen",
        "status": "new",
        "outreach_status": "ready_to_send",
        "consent_confirmed": True,
        "metadata": {
            "marketplace": "indiamart.com",
            "city": "New Delhi",
            "test_lead": True,
            "note": "Demo lead for testing outreach",
        },
    },
    {
        "wire_external_id": "test:divya-s",
        "lead_origin": "wire",
        "source_channel": "IndiaMART",
        "sender_name": "Divya S.",
        "email": "ds83958@gmail.com",
        "phone": "8755842555",
        "company": "Divya S.",
        "subject": "Buying Google Pixel",
        "message_body": (
            "Hi, I'm Divya S. based in Bangalore. I'm looking to buy a Google Pixel. "
            "Please share available models and pricing."
        ),
        "score": 80,
        "intent_needs": "Buying Google Pixel smartphone",
        "status": "new",
        "outreach_status": "ready_to_send",
        "consent_confirmed": True,
        "metadata": {
            "marketplace": "indiamart.com",
            "city": "Bangalore",
            "test_lead": True,
            "note": "Demo lead for testing outreach",
        },
    },
]


def seed_test_leads(db: Session) -> int:
    """Insert or update test leads. Returns number of leads upserted."""
    count = 0
    for row in TEST_LEADS:
        wire_id = row["wire_external_id"]
        metadata = row.get("metadata") or {}
        city = metadata.get("city", "")

        payload = {
            k: v for k, v in row.items() if k != "metadata"
        }
        payload["metadata_json"] = json.dumps(metadata)
        payload["ai_summary"] = (
            f"B2B supplier on IndiaMART ({city}). {row.get('intent_needs', '')}"
        )

        existing = db.scalar(select(Lead).where(Lead.wire_external_id == wire_id))
        if existing:
            for key, value in payload.items():
                setattr(existing, key, value)
        else:
            db.add(Lead(**payload))
        count += 1

    db.commit()
    logger.info("Seeded %s test leads", count)
    return count
