#include <errno.h>
#include <fcntl.h>
#include <sys/file.h>
#include <unistd.h>

static int instance_descriptor = -1;

int XNAcquireInstanceLockAtPath(const char *path) {
    if (instance_descriptor >= 0) return 1;
    int descriptor = open(path, O_CREAT | O_RDWR | O_CLOEXEC, 0600);
    if (descriptor < 0) return -1;
    if (flock(descriptor, LOCK_EX | LOCK_NB) != 0) {
        int busy = errno == EWOULDBLOCK || errno == EAGAIN;
        close(descriptor);
        return busy ? 0 : -1;
    }
    instance_descriptor = descriptor;
    return 1;
}
