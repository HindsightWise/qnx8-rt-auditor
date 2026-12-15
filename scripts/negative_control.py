"""Negative-control mutation tripwire for devpost-qnx-31083."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _run_mutated(rel_path: str, old_token: str, new_token: str) -> int:
    with tempfile.TemporaryDirectory(prefix="qnx_negctl_") as tmp:
        work = Path(tmp)
        for item in ("src", "tests", "qnx_target"):
            shutil.copytree(PROJECT_ROOT / item, work / item)
        target = work / rel_path
        content = target.read_text(encoding="utf-8")
        if old_token not in content:
            print(f"MUTATION_SETUP_ERROR: {old_token!r} not found", file=sys.stderr)
            return 0
        target.write_text(content.replace(old_token, new_token, 1), encoding="utf-8")
        proc = subprocess.run(
            ["python3", "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"],
            cwd=str(work),
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            print(f"EXPECTED_REJECTION: test suite caught mutation in {rel_path}", file=sys.stderr)
            return 1
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--corrupt-deadline-check", action="store_true")
    group.add_argument("--corrupt-world-writable-check", action="store_true")
    args = parser.parse_args(argv)

    if args.corrupt_deadline_check:
        return _run_mutated(
            "src/features/rt_schedulability/__init__.py",
            "if r_next > task.deadline_us:",
            "if False:",
        )
    if args.corrupt_world_writable_check:
        return _run_mutated(
            "src/features/ifs_parser/__init__.py",
            "if mode_val & 0o002:",
            "if False:",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
