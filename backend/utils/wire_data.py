from __future__ import annotations

from typing import Any


def unwrap_wire_data(job: dict[str, Any] | None) -> Any:
    """Extract payload from a completed Wire job response."""
    if not job:
        return None
    data = job.get("data")
    if isinstance(data, dict) and data.get("status") == "ok":
        return data.get("data") or data
    return data
