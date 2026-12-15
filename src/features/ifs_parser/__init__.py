"""QNX 8.0 mkifs (.build) Image Filesystem manifest parser and security auditor."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from src.kernel.models import AuditFinding, IfsEntry

_PERMS_RE = re.compile(r"perms=([0-7]{3,4})")
_UID_RE = re.compile(r"uid=(\d+)")
_GID_RE = re.compile(r"gid=(\d+)")


def parse_ifs_buildfile(text: str) -> tuple[IfsEntry, ...]:
    """Parse a QNX 8.0 mkifs .build file into structured entries."""
    entries: list[IfsEntry] = []
    section = "header"
    for idx, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("[+script]"):
            section = "script"
        elif stripped.startswith("[virtual="):
            section = "virtual"
        elif stripped == "[data=c]" or stripped.startswith("[perms="):
            section = "files"

        perms_m = _PERMS_RE.search(stripped)
        uid_m = _UID_RE.search(stripped)
        gid_m = _GID_RE.search(stripped)
        target = stripped.split("=")[0].strip() if "=" in stripped and not stripped.startswith("[") else stripped
        entries.append(
            IfsEntry(
                line_no=idx,
                raw_line=stripped,
                section=section,
                perms=perms_m.group(1) if perms_m else None,
                uid=int(uid_m.group(1)) if uid_m else None,
                gid=int(gid_m.group(1)) if gid_m else None,
                target_path=target,
            )
        )
    return tuple(entries)


def audit_ifs_buildfile(text: str) -> dict[str, Any]:
    """Audit a QNX 8.0 mkifs .build manifest for boot & least-privilege security hazards."""
    entries = parse_ifs_buildfile(text)
    findings: list[AuditFinding] = []
    joined = "\n".join(e.raw_line for e in entries)

    has_procnto = "procnto-smp" in joined or "procnto-smp-instr" in joined
    has_startup = "startup-" in joined
    has_slogger2 = "slogger2" in joined
    has_secpol = "secpol" in joined or "procmgr_ability" in joined or "on -u" in joined

    if not has_procnto:
        findings.append(AuditFinding("QNX-IFS-001", "CRITICAL", "Missing QNX 8.0 procnto microkernel binary."))
    if not has_startup:
        findings.append(AuditFinding("QNX-IFS-002", "HIGH", "Missing board/QEMU startup-* bootstrap binary."))
    if not has_slogger2:
        findings.append(AuditFinding("QNX-IFS-003", "MEDIUM", "Missing slogger2 system logger in IFS boot script."))
    if not has_secpol:
        findings.append(
            AuditFinding(
                "QNX-IFS-004",
                "MEDIUM",
                "No secpol / procmgr_ability / non-root 'on -u' privilege drop detected in IFS manifest.",
            )
        )

    for entry in entries:
        if entry.perms is not None:
            mode_val = int(entry.perms, 8)
            if mode_val & 0o002:
                findings.append(
                    AuditFinding(
                        "QNX-IFS-005",
                        "CRITICAL",
                        f"World-writable IFS permission {entry.perms} on line {entry.line_no}.",
                        line_no=entry.line_no,
                    )
                )

    critical_count = sum(1 for f in findings if f.severity == "CRITICAL")
    return {
        "entries_parsed": len(entries),
        "has_procnto": has_procnto,
        "has_startup": has_startup,
        "has_slogger2": has_slogger2,
        "has_least_privilege": has_secpol,
        "critical_findings": critical_count,
        "passed": critical_count == 0,
        "findings": [f.to_dict() for f in findings],
    }


def audit_ifs_file(path: str | Path) -> dict[str, Any]:
    return audit_ifs_buildfile(Path(path).read_text(encoding="utf-8"))


__all__ = ["audit_ifs_buildfile", "audit_ifs_file", "parse_ifs_buildfile"]
