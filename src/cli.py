"""Host CLI entrypoint for QNX 8.0 IFS & Real-Time Schedulability Auditor."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.features.ifs_parser import audit_ifs_file
from src.features.rt_schedulability import analyze_tasks_file


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="qnx8-rt-auditor",
        description="Host-based QNX Neutrino RTOS 8.0 mkifs & RTA/APS schedulability auditor.",
    )
    parser.add_argument("--buildfile", required=True, help="Path to QNX 8.0 .build manifest.")
    parser.add_argument("--tasks", required=True, help="Path to QNX 8.0 RT task table JSON.")
    parser.add_argument("--output", default="state/audit_report.json")
    args = parser.parse_args(argv)

    ifs_report = audit_ifs_file(args.buildfile)
    rt_report = analyze_tasks_file(args.tasks)
    passed = bool(ifs_report["passed"] and rt_report["all_schedulable"])
    report = {
        "target_os": "QNX Neutrino RTOS 8.0",
        "ifs_audit": ifs_report,
        "rt_schedulability": rt_report,
        "overall_passed": passed,
    }
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"[qnx8-rt-auditor] ifs_passed={ifs_report['passed']} "
        f"rt_schedulable={rt_report['all_schedulable']} util={rt_report['total_utilization']} output={out_path}"
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
