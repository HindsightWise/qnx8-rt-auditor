# QNX 8.0 IFS & Real-Time Schedulability Auditor (`qnx8-rt-auditor`)

**Category:** Developer Tooling & Host Tools (QNX Global Hackathon)  
**Target OS:** QNX Neutrino RTOS 8.0 (`aarch64le` QEMU `virt` / Raspberry Pi 5)  
**License:** Apache-2.0 (`LICENSE`)

`qnx8-rt-auditor` is a zero-dependency host verification tool for **QNX Neutrino RTOS 8.0** engineers. It catches Image Filesystem (`mkifs`) security and boot hazards alongside exact real-time schedulability and Adaptive Partitioning Scheduler (APS) failures in milliseconds before flashing QEMU or target hardware.

## Platform, QNX Version, Target, and Toolchain

| Field | Specification |
| :--- | :--- |
| **QNX Version** | QNX Neutrino RTOS 8.0 (QNX SDP 8.0 / QNX Everywhere) |
| **Target Hardware / Emulator** | `aarch64le` QEMU `virt` (`startup-qemu-virt`, `procnto-smp-instr`) and Raspberry Pi 5 |
| **Host Platforms** | macOS, Linux, Windows (Python 3.10+ standard library only, zero external packages) |
| **Target Cross-Build Toolchain** | QNX SDP 8.0 `qcc -Vgcc_ntoaarch64le` and `mkifs` (`qnx_target/Makefile`) |

## Evidence of QNX 8.0 Use

1. **QNX 8.0 `mkifs` Manifest Auditor (`src/features/ifs_parser/__init__.py`):**
   - `parse_ifs_buildfile()` and `audit_ifs_buildfile()` parse QNX `.build` sections (`[virtual=aarch64le,raw]`, `[+script]`, `[data=c]`, `[perms=... uid=... gid=...]`).
   - Enforces five QNX 8.0 boot and least-privilege rules: `QNX-IFS-001` (missing `procnto-smp` / `procnto-smp-instr` microkernel), `QNX-IFS-002` (missing `startup-*` bootstrap binary), `QNX-IFS-003` (missing `slogger2`), `QNX-IFS-004` (missing `secpol` / `procmgr_ability` / `on -u` non-root privilege drop), and `QNX-IFS-005` (world-writable IFS mode `mode & 0o002`).
2. **Exact Response-Time Analysis (RTA) & APS Budget Verifier (`src/features/rt_schedulability/__init__.py`):**
   - `analyze_qnx_schedulability()` and `analyze_tasks_file()` evaluate fixed-priority Response-Time Analysis across QNX 8.0 priority bands `1..255` (`255` highest to `1` lowest) and scheduling policies (`SCHED_FIFO`, `SCHED_RR`, `SCHED_SPORADIC`).
   - Enforces `QNX-RT-001`..`QNX-RT-003` (priority, policy, timing sanity), `QNX-APS-001` (sum of Adaptive Partitioning Scheduler budgets `<= 100.0%`), and `QNX-RTA-001` (exact worst-case response time `WCRT <= Deadline`).
3. **Native QNX 8.0 C99 Target Artifacts (`qnx_target/`):**
   - `qnx_target/rt_heartbeat.c`: Native `<sys/neutrino.h>`, `<sys/netmgr.h>`, and `<sys/siginfo.h>` deterministic 1 ms pulse loop using `ChannelCreate(0)`, `ConnectAttach(ND_LOCAL_NODE, 0, chid, _NTO_SIDE_CHANNEL, 0)`, `SIGEV_PULSE_INIT(..., SIGEV_PULSE_PRIO_INHERIT, ...)`, `timer_create(CLOCK_MONOTONIC, ...)`, and `MsgReceivePulse(...)`.
   - `qnx_target/Makefile`: Cross-compiles `rt_heartbeat` with `qcc -Vgcc_ntoaarch64le -O2 -Wall -Wextra` and builds `qnx8_qemu.ifs` via `mkifs`.
   - `qnx_target/qnx8_aarch64_qemu.build` & `qnx_target/rt_tasks.json`: Reproducible QNX 8.0 `aarch64le` QEMU boot manifest and 4-thread real-time task table (`ControlLoop` 45%, `Telemetry` 35%, `Diagnostics` 20% = 100.0% APS budget; `0.4` CPU utilization; WCRTs `120`, `470`, `1390`, `3180 us`).

## Architecture (Vertical Slices)

```text
qnx8-rt-auditor/
├── LICENSE                               # Apache-2.0
├── README.md                             # Build, test, and QNX 8.0 evidence guide
├── src/
│   ├── cli.py                            # Host CLI entrypoint (returns exit 0 / 1 for CI gates)
│   ├── kernel/models.py                  # Immutable IfsEntry, RtTask, AuditFinding dataclasses
│   └── features/
│       ├── ifs_parser/__init__.py        # QNX 8.0 mkifs .build security auditor
│       └── rt_schedulability/__init__.py # Exact RTA (prio 1..255) & APS budget verifier
├── qnx_target/
│   ├── rt_heartbeat.c                    # Native QNX 8.0 <sys/neutrino.h> 1 ms pulse loop
│   ├── Makefile                          # qcc -Vgcc_ntoaarch64le + mkifs build targets
│   ├── qnx8_aarch64_qemu.build           # QNX 8.0 aarch64le QEMU IFS manifest
│   └── rt_tasks.json                     # 4-thread QNX real-time schedule & APS table
├── tests/test_qnx_auditor.py             # Unit + AST zero-cross-feature-import tests
└── scripts/negative_control.py           # Mutation tripwires proving non-vacuous checks
```

## Build, Test, and Run Instructions

### 1. Host Verification (macOS / Linux / Windows — Python 3.10+)

```bash
# Run unit and AST module-isolation tests (4/4 passing, zero external packages)
python3 -m unittest discover -s tests -p 'test_*.py' -v

# Audit the QNX 8.0 QEMU buildfile and real-time task schedule
python3 -m src.cli \
  --buildfile qnx_target/qnx8_aarch64_qemu.build \
  --tasks qnx_target/rt_tasks.json \
  --output state/audit_report.json

# Expected output (exit 0):
# [qnx8-rt-auditor] ifs_passed=True rt_schedulable=True util=0.4 output=state/audit_report.json

# Verify negative-control mutation tripwires reject weakened safety checks (both exit 1):
python3 scripts/negative_control.py --corrupt-deadline-check
python3 scripts/negative_control.py --corrupt-world-writable-check
```

### 2. QNX SDP 8.0 Target Cross-Compilation & QEMU Boot

```bash
# Source your QNX SDP 8.0 environment (QNX Everywhere)
source ~/qnx800/qnxsdp-env.sh

# Cross-compile rt_heartbeat for aarch64le and build the QNX 8.0 IFS image
cd qnx_target
make all && make ifs

# Boot the verified QNX 8.0 image under QEMU aarch64 virt
qemu-system-aarch64 -M virt -cpu cortex-a57 -m 1G -nographic -kernel qnx8_qemu.ifs
```
