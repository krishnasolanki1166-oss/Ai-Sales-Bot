from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from agents.lead_finder import LeadFinder
from agents.lead_scorer import LeadScorer
from agents.needs_analyzer import NeedsAnalyzer
from agents.wire_email_generator import WireEmailGenerator
from config import get_settings
from models.email_draft import EmailDraft
from models.lead import Lead
from services.gmail_service import GmailService
from utils.email_parser import extract_email, extract_phone

logger = logging.getLogger(__name__)


class OutreachPipeline:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.finder = LeadFinder()
        self.scorer = LeadScorer()
        self.needs_analyzer = NeedsAnalyzer()
        self.email_generator = WireEmailGenerator()
        self.gmail = GmailService()

    def run(
        self,
        db: Session,
        business: str,
        *,
        auto_send: bool | None = None,
        min_score: int | None = None,
        max_leads: int | None = None,
    ) -> dict[str, Any]:
        auto_send = (
            self.settings.wire_auto_send if auto_send is None else auto_send
        )
        min_score = min_score if min_score is not None else self.settings.wire_min_score
        max_leads = max_leads or self.settings.wire_max_leads_per_run

        if auto_send and not self.gmail.is_authenticated:
            raise RuntimeError(
                "Gmail must be connected to auto-send emails. Connect in Settings first."
            )

        logger.info("Wire outreach: finding leads for %s", business)
        try:
            raw = self.finder.find(business)
        except Exception as exc:
            logger.exception("Lead finder failed")
            raise RuntimeError(f"Wire lead discovery failed: {exc}") from exc

        if not raw:
            return self._empty_result(business, auto_send, min_score)

        scored = self.scorer.score_all(raw, business, use_ai=False)[:max_leads]

        saved_count = 0
        emailed = 0
        skipped_no_contact = 0
        below_min_score = 0
        with_phone = 0
        results: list[dict[str, Any]] = []

        for item in scored:
            score = int(item.get("score") or 0)
            wire_id = item.get("wire_external_id")
            if not wire_id:
                continue

            try:
                lead_row = self._upsert_wire_lead(db, item, analyze_needs=False)
                lead_row.score = score
                saved_count += 1
            except Exception as exc:
                logger.exception("Failed to save lead %s", wire_id)
                results.append(
                    {
                        "id": 0,
                        "source": item.get("source"),
                        "title": item.get("title"),
                        "score": score,
                        "email": item.get("email"),
                        "phone": item.get("phone"),
                        "outreach_status": "save_failed",
                        "error": str(exc),
                    }
                )
                continue

            email = (lead_row.email or "").strip()
            phone = (lead_row.phone or "").strip()
            has_email = bool(email and "@" in email)
            has_phone = bool(phone)

            if has_phone:
                with_phone += 1

            result_entry: dict[str, Any] = {
                "id": lead_row.id,
                "source": item.get("source"),
                "title": item.get("title") or lead_row.subject,
                "score": score,
                "email": email or None,
                "phone": phone or None,
                "outreach_status": lead_row.outreach_status,
            }

            if score < min_score:
                lead_row.outreach_status = "below_threshold"
                below_min_score += 1
                result_entry["outreach_status"] = "below_threshold"
                results.append(result_entry)
                continue

            if not has_email and not has_phone:
                lead_row.outreach_status = "no_contact"
                skipped_no_contact += 1
                result_entry["outreach_status"] = "no_contact"
                results.append(result_entry)
                continue

            if not has_email:
                lead_row.outreach_status = "ready_to_call"
                lead_row.intent_needs = self.needs_analyzer.analyze(item, business)
                result_entry["outreach_status"] = "ready_to_call"
                results.append(result_entry)
                continue

            lead_row.intent_needs = self.needs_analyzer.analyze(item, business)

            if not auto_send:
                lead_row.outreach_status = "ready_to_send"
                result_entry["outreach_status"] = "ready_to_send"
                results.append(result_entry)
                continue

            try:
                self._send_to_lead(db, lead_row, item, business)
                emailed += 1
                result_entry["outreach_status"] = "emailed"
            except Exception as exc:
                logger.exception("Failed to email lead %s", lead_row.id)
                lead_row.outreach_status = "send_failed"
                result_entry["outreach_status"] = "send_failed"
                result_entry["error"] = str(exc)

            results.append(result_entry)
            time.sleep(self.settings.wire_send_delay_seconds)

        try:
            db.commit()
        except Exception as exc:
            db.rollback()
            logger.exception("Database commit failed")
            raise RuntimeError(f"Failed to save leads: {exc}") from exc

        return {
            "business": business,
            "found": len(raw),
            "saved": saved_count,
            "emailed": emailed,
            "skipped_no_email": skipped_no_contact,
            "skipped_no_contact": skipped_no_contact,
            "with_phone": with_phone,
            "below_min_score": below_min_score,
            "auto_send": auto_send,
            "min_score": min_score,
            "leads": results,
        }

    def _empty_result(self, business: str, auto_send: bool, min_score: int) -> dict:
        return {
            "business": business,
            "found": 0,
            "saved": 0,
            "emailed": 0,
            "skipped_no_email": 0,
            "skipped_no_contact": 0,
            "with_phone": 0,
            "below_min_score": 0,
            "auto_send": auto_send,
            "min_score": min_score,
            "leads": [],
        }

    def _upsert_wire_lead(
        self,
        db: Session,
        item: dict[str, Any],
        *,
        analyze_needs: bool = True,
    ) -> Lead:
        wire_id = item["wire_external_id"]
        existing = db.scalar(select(Lead).where(Lead.wire_external_id == wire_id))

        text = f"{item.get('title', '')}\n{item.get('content', '')}"
        email = (item.get("email") or "").strip() or extract_email(text) or ""
        phone = (item.get("phone") or "").strip() or extract_phone(text)
        company = item.get("company") or (item.get("metadata") or {}).get("company_name")
        sender_name = (
            item.get("sender_name")
            or company
            or item.get("title", "Lead")[:80]
        )

        business = self.settings.business_context
        needs = self.needs_analyzer.analyze(item, business) if analyze_needs else None

        payload = {
            "lead_origin": "wire",
            "source_channel": item.get("source"),
            "sender_name": str(sender_name)[:255],
            "email": email[:255],
            "company": str(company)[:255] if company else None,
            "phone": str(phone)[:64] if phone else None,
            "subject": (item.get("title") or "")[:512],
            "message_body": item.get("content") or "",
            "score": int(item.get("score") or 0),
            "intent_needs": needs,
            "metadata_json": json.dumps(item.get("metadata") or {}),
            "consent_confirmed": False,
            "outreach_status": "scored",
            "status": "new",
        }

        if existing:
            for key, value in payload.items():
                setattr(existing, key, value)
            return existing

        lead = Lead(wire_external_id=wire_id, **payload)
        db.add(lead)
        db.flush()
        return lead

    def _send_to_lead(
        self,
        db: Session,
        lead_row: Lead,
        item: dict[str, Any],
        business: str,
    ) -> None:
        needs = lead_row.intent_needs or ""
        lead_dict = {
            "sender_name": lead_row.sender_name,
            "email": lead_row.email,
            "title": lead_row.subject,
            "content": lead_row.message_body,
            "source": lead_row.source_channel,
            "score": lead_row.score,
        }
        content = self.email_generator.generate(lead_dict, needs, business)

        draft = EmailDraft(
            lead_id=lead_row.id,
            subject=content["subject"],
            body=content["body"],
            draft_type="outbound",
            status="pending_review",
        )
        db.add(draft)
        db.flush()

        self.gmail.send_email(lead_row.email, draft.subject, draft.body)

        draft.status = "sent"
        draft.sent_at = datetime.now(timezone.utc)
        lead_row.outreach_status = "emailed"
        lead_row.status = "contacted"
        logger.info(
            "Auto-sent wire outreach to %s (score=%s)",
            lead_row.email,
            lead_row.score,
        )
