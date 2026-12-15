/*
 * QNX Neutrino RTOS 8.0 Deterministic Pulse Heartbeat Sample
 * Build: qcc -Vgcc_ntoaarch64le -O2 -Wall -Wextra -o rt_heartbeat rt_heartbeat.c
 */
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#ifdef __QNX__
#include <sys/neutrino.h>
#include <sys/netmgr.h>
#include <sys/siginfo.h>
#endif

#define PULSE_CODE_HEARTBEAT (_PULSE_CODE_MINAVAIL + 1)

int main(void) {
#ifdef __QNX__
    int chid = ChannelCreate(0);
    if (chid == -1) {
        perror("ChannelCreate");
        return EXIT_FAILURE;
    }

    int coid = ConnectAttach(ND_LOCAL_NODE, 0, chid, _NTO_SIDE_CHANNEL, 0);
    if (coid == -1) {
        perror("ConnectAttach");
        return EXIT_FAILURE;
    }

    struct sigevent ev;
    SIGEV_PULSE_INIT(&ev, coid, SIGEV_PULSE_PRIO_INHERIT, PULSE_CODE_HEARTBEAT, 0);

    timer_t tid;
    if (timer_create(CLOCK_MONOTONIC, &ev, &tid) == -1) {
        perror("timer_create");
        return EXIT_FAILURE;
    }

    struct itimerspec its;
    its.it_value.tv_sec = 0;
    its.it_value.tv_nsec = 1000000;    /* 1 ms initial delay */
    its.it_interval.tv_sec = 0;
    its.it_interval.tv_nsec = 1000000; /* 1 ms deterministic period */

    if (timer_settime(tid, 0, &its, NULL) == -1) {
        perror("timer_settime");
        return EXIT_FAILURE;
    }

    struct _pulse pulse;
    for (int tick = 0; tick < 10; ++tick) {
        int rcvid = MsgReceivePulse(chid, &pulse, sizeof(pulse), NULL);
        if (rcvid == 0 && pulse.code == PULSE_CODE_HEARTBEAT) {
            printf("[qnx8-rt-heartbeat] tick=%d\n", tick);
        }
    }

    timer_delete(tid);
    ConnectDetach(coid);
    ChannelDestroy(chid);
#else
    printf("[qnx8-rt-heartbeat] Host syntax check only; compile with QNX SDP 8.0 qcc -Vgcc_ntoaarch64le\n");
#endif
    return EXIT_SUCCESS;
}
