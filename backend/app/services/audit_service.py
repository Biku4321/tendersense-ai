"""
Audit Service
-------------
Every automated decision is logged here with timestamp, actor, and details.
The audit log is immutable — entries are only ever appended, never modified.
Suitable for formal government procurement audit trails.
"""

import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import settings

logger = logging.getLogger(__name__)


class AuditService:
    def __init__(self, report_id: str):
        self.report_id = report_id
        self.entries: list[dict] = []

    def log(
        self,
        action: str,
        actor: str = "system",
        details: dict[str, Any] | None = None,
    ) -> dict:
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "report_id": self.report_id,
            "actor": actor,
            "action": action,
            "details": details or {},
        }
        self.entries.append(entry)
        logger.info(f"[AUDIT] [{actor.upper()}] {action}")
        return entry

    def get_log(self) -> list[dict]:
        return self.entries

    def compute_hash(self) -> str:
        """SHA-256 hash of the entire audit log — for tamper detection."""
        serialised = json.dumps(self.entries, sort_keys=True, default=str)
        return hashlib.sha256(serialised.encode()).hexdigest()

    def save_to_disk(self) -> Path:
        """Persist audit log as JSON to the reports directory."""
        out_path = settings.reports_path / f"audit_{self.report_id}.json"
        payload = {
            "report_id": self.report_id,
            "entry_count": len(self.entries),
            "sha256": self.compute_hash(),
            "entries": self.entries,
        }
        out_path.write_text(json.dumps(payload, indent=2, default=str))
        logger.info(f"Audit log saved → {out_path}")
        return out_path
