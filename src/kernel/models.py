"""Immutable kernel schemas for QNX 8.0 mkifs and real-time schedulability analysis."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class IfsEntry:
    line_no: int
    raw_line: str
    section: str
    perms: str | None = None
    uid: int | None = None
    gid: int | None = None
    target_path: str = ""


@dataclass(frozen=True, slots=True)
class RtTask:
    name: str
    priority: int
    policy: str
    wcet_us: float
    period_us: float
    deadline_us: float
    aps_partition: str = "System"
    aps_budget_pct: float = 100.0


@dataclass(frozen=True, slots=True)
class AuditFinding:
    rule_id: str
    severity: str
    message: str
    line_no: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "severity": self.severity,
            "message": self.message,
            "line_no": self.line_no,
        }
