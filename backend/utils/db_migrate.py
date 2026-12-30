from __future__ import annotations

import logging

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)

LEAD_COLUMNS = {
    "lead_origin": "VARCHAR(16) DEFAULT 'gmail'",
    "wire_external_id": "VARCHAR(128)",
    "score": "INTEGER DEFAULT 0",
    "intent_needs": "TEXT",
    "source_channel": "VARCHAR(32)",
    "metadata_json": "TEXT",
    "outreach_status": "VARCHAR(32) DEFAULT 'new'",
}


def migrate_leads_table(engine: Engine) -> None:
    inspector = inspect(engine)
    if "leads" not in inspector.get_table_names():
        return

    existing = {col["name"] for col in inspector.get_columns("leads")}
    with engine.begin() as conn:
        for name, ddl in LEAD_COLUMNS.items():
            if name not in existing:
                conn.execute(text(f"ALTER TABLE leads ADD COLUMN {name} {ddl}"))
                logger.info("Added column leads.%s", name)

        if "email" in existing:
            # SQLite: email may be NOT NULL from older schema; new rows use empty string
            pass
