# QNX SDP 8.0 Cross-Compilation Makefile (Target: aarch64le QEMU / Raspberry Pi 5)
# Requires sourcing ~/qnx800/qnxsdp-env.sh before running `make`

QCC ?= qcc
TARGET_ARCH ?= gcc_ntoaarch64le
CFLAGS ?= -V$(TARGET_ARCH) -O2 -Wall -Wextra -D_QNX_SOURCE

all: rt_heartbeat

rt_heartbeat: rt_heartbeat.c
	$(QCC) $(CFLAGS) -o $@ $<

ifs: qnx8_aarch64_qemu.build rt_heartbeat
	mkifs -v qnx8_aarch64_qemu.build qnx8_aarch64_qemu.ifs

clean:
	rm -f rt_heartbeat qnx8_aarch64_qemu.ifs
