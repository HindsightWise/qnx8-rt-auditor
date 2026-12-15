"""Exact Response-Time Analysis (RTA) & QNX 8.0 Adaptive Partitioning Scheduler (APS) verifier."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Iterable

from src.kernel.models import AuditFinding, RtTask

QNX_MIN_PRIORITY = 1
QNX_MAX_PRIORITY = 255
VALID_POLICIES = frozenset({"SCHED_FIFO", "SCHED_RR", "SCHED_SPORADIC"})


def analyze_qnx_schedulability(tasks: Iterable[RtTask]) -> dict[str, Any]:
    """Run exact fixed-priority Response-Time Analysis (RTA) and APS partition budget verification."""
    task_list = list(tasks)
    findings: list[AuditFinding] = []
    if not task_list:
        raise ValueError("Task table must contain at least one QNX real-time thread")

    # Validate QNX 8.0 priority bounds and scheduling policies
    aps_budgets: dict[str, float] = {}
    for t in task_list:
        if not (QNX_MIN_PRIORITY <= t.priority <= QNX_MAX_PRIORITY):
            findings.append(
                AuditFinding("QNX-RT-001", "CRITICAL", f"Thread {t.name!r} priority {t.priority} outside QNX 1..255.")
            )
        if t.policy not in VALID_POLICIES:
            findings.append(
                AuditFinding("QNX-RT-002", "CRITICAL", f"Thread {t.name!r} has invalid policy {t.policy!r}.")
            )
        if t.wcet_us <= 0 or t.period_us <= 0 or t.deadline_us <= 0 or t.wcet_us > t.deadline_us:
            findings.append(
                AuditFinding("QNX-RT-003", "CRITICAL", f"Thread {t.name!r} has invalid timing parameters.")
            )
        aps_budgets[t.aps_partition] = t.aps_budget_pct

    total_aps_budget = round(sum(aps_budgets.values()), 4)
    if total_aps_budget > 100.0 + 1e-6:
        findings.append(
            AuditFinding(
                "QNX-APS-001",
                "CRITICAL",
                f"APS partition budgets sum to {total_aps_budget}% (> 100% hard QNX kernel limit).",
            )
        )

    # Sort highest QNX priority first (QNX 255 = highest, 1 = lowest)
    ordered = sorted(task_list, key=lambda t: (-t.priority, t.deadline_us, t.name))
    utilization = sum(t.wcet_us / t.period_us for t in ordered)

    per_task_results: list[dict[str, Any]] = []
    for idx, task in enumerate(ordered):
        higher = ordered[:idx]
        r_prev = task.wcet_us
        schedulable = True
        for _ in range(128):
            interference = sum(math.ceil(r_prev / hp.period_us) * hp.wcet_us for hp in higher)
            r_next = task.wcet_us + interference
            if r_next > task.deadline_us:
                schedulable = False
                r_prev = r_next
                break
            if abs(r_next - r_prev) < 1e-9:
                r_prev = r_next
                break
            r_prev = r_next

        if not schedulable:
            findings.append(
                AuditFinding(
                    "QNX-RTA-001",
                    "CRITICAL",
                    f"Thread {task.name!r} (prio={task.priority}) misses deadline: WCRT={r_prev:.1f}us > D={task.deadline_us:.1f}us.",
                )
            )
        per_task_results.append({
            "name": task.name,
            "priority": task.priority,
            "policy": task.policy,
            "wcet_us": task.wcet_us,
            "period_us": task.period_us,
            "deadline_us": task.deadline_us,
            "wcrt_us": round(r_prev, 3),
            "schedulable": schedulable,
        })

    critical_count = sum(1 for f in findings if f.severity == "CRITICAL")
    return {
        "task_count": len(ordered),
        "total_utilization": round(utilization, 6),
        "aps_budget_sum_pct": total_aps_budget,
        "all_schedulable": critical_count == 0,
        "tasks": per_task_results,
        "findings": [f.to_dict() for f in findings],
    }


def analyze_tasks_file(path: str | Path) -> dict[str, Any]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    items = raw if isinstance(raw, list) else raw.get("tasks", [])
    tasks = [
        RtTask(
            name=str(item["name"]),
            priority=int(item["priority"]),
            policy=str(item.get("policy", "SCHED_FIFO")),
            wcet_us=float(item["wcet_us"]),
            period_us=float(item["period_us"]),
            deadline_us=float(item["deadline_us"]),
            aps_partition=str(item.get("aps_partition", "System")),
            aps_budget_pct=float(item.get("aps_budget_pct", 100.0)),
        )
        for item in items
    ]
    return analyze_qnx_schedulability(tasks)


__all__ = ["analyze_qnx_schedulability", "analyze_tasks_file"]
