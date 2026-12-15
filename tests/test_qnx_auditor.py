"""Unit and AST boundary tests for QNX 8.0 IFS & Real-Time Schedulability Auditor."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

from src.features.ifs_parser import audit_ifs_buildfile, audit_ifs_file
from src.features.rt_schedulability import analyze_qnx_schedulability, analyze_tasks_file
from src.kernel.models import RtTask

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestQnx8Auditor(unittest.TestCase):
    def test_clean_qnx8_buildfile_passes(self) -> None:
        res = audit_ifs_file(PROJECT_ROOT / "qnx_target" / "qnx8_aarch64_qemu.build")
        self.assertTrue(res["passed"])
        self.assertTrue(res["has_procnto"])
        self.assertTrue(res["has_startup"])
        self.assertTrue(res["has_slogger2"])
        self.assertTrue(res["has_least_privilege"])
        self.assertEqual(res["critical_findings"], 0)

    def test_world_writable_and_missing_procnto_fail(self) -> None:
        bad_ifs = "[perms=0777 uid=0 gid=0]\nmy_bin\n"
        res = audit_ifs_buildfile(bad_ifs)
        self.assertFalse(res["passed"])
        rule_ids = {f["rule_id"] for f in res["findings"]}
        self.assertIn("QNX-IFS-001", rule_ids)
        self.assertIn("QNX-IFS-005", rule_ids)

    def test_qnx8_rta_and_aps_schedulability(self) -> None:
        ok = analyze_tasks_file(PROJECT_ROOT / "qnx_target" / "rt_tasks.json")
        self.assertTrue(ok["all_schedulable"])
        self.assertEqual(ok["aps_budget_sum_pct"], 100.0)
        self.assertLess(ok["total_utilization"], 0.7)

        # Overloaded task misses deadline -> must fail
        overloaded = [
            RtTask("hi", 60, "SCHED_FIFO", 600, 1000, 1000, "A", 60.0),
            RtTask("lo", 20, "SCHED_FIFO", 600, 1000, 1000, "B", 60.0),
        ]
        bad = analyze_qnx_schedulability(overloaded)
        self.assertFalse(bad["all_schedulable"])
        rule_ids = {f["rule_id"] for f in bad["findings"]}
        self.assertIn("QNX-RTA-001", rule_ids)
        self.assertIn("QNX-APS-001", rule_ids)

    def test_zero_cross_feature_sibling_imports(self) -> None:
        features_root = PROJECT_ROOT / "src" / "features"
        bricks = [p for p in features_root.iterdir() if p.is_dir() and not p.name.startswith("__")]
        names = {p.name for p in bricks}
        for brick in bricks:
            for py_file in brick.rglob("*.py"):
                tree = ast.parse(py_file.read_text(encoding="utf-8"))
                for node in ast.walk(tree):
                    if isinstance(node, ast.ImportFrom) and node.module:
                        parts = node.module.split(".")
                        if len(parts) >= 3 and parts[0] == "src" and parts[1] == "features":
                            self.assertNotIn(parts[2], names - {brick.name})


if __name__ == "__main__":
    unittest.main()
