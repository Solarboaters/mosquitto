#define _GNU_SOURCE
#include <dlfcn.h>
#include <signal.h>
#include <sys/epoll.h>
#include <poll.h>
#include <unistd.h>

static int injected;
static void before_wait(int timeout)
{
    if (!injected && timeout > 1000) {
        injected = 1;
        write(2, "TEST: SIGTERM immediately before blocking wait\n", 45);
        raise(SIGTERM);
    }
}

int epoll_wait(int fd, struct epoll_event *events, int maxevents, int timeout)
{
    int (*real_wait)(int, struct epoll_event *, int, int) = dlsym(RTLD_NEXT, "epoll_wait");
    before_wait(timeout);
    return real_wait(fd, events, maxevents, timeout);
}

int poll(struct pollfd *fds, nfds_t nfds, int timeout)
{
    int (*real_wait)(struct pollfd *, nfds_t, int) = dlsym(RTLD_NEXT, "poll");
    before_wait(timeout);
    return real_wait(fds, nfds, timeout);
}
