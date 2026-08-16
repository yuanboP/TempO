#define _GNU_SOURCE
#include <dlfcn.h>
#include <fcntl.h>
#include <limits.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <sys/uio.h>
#include <unistd.h>

static unsigned char watched[65536];
static uint64_t total;
static char watch_path[PATH_MAX];
static const char *count_path;
static __thread int inside;

static void publish(void) {
  if (!count_path || inside) return;
  inside = 1;
  int fd = (int)syscall(SYS_openat, AT_FDCWD, count_path,
                        O_WRONLY | O_CREAT | O_TRUNC, 0644);
  if (fd >= 0) {
    syscall(SYS_write, fd, &total, sizeof(total));
    syscall(SYS_close, fd);
  }
  inside = 0;
}

__attribute__((constructor)) static void initialize(void) {
  const char *raw = getenv("WATCH_PATH");
  count_path = getenv("COUNT_FILE");
  if (raw) {
    char *resolved = realpath(raw, watch_path);
    if (!resolved) watch_path[0] = '\0';
  }
  publish();
}

static int matches(const char *path) {
  if (!path || !watch_path[0]) return 0;
  char resolved[PATH_MAX];
  return realpath(path, resolved) && strcmp(resolved, watch_path) == 0;
}

static void mark(int fd, const char *path) {
  if (fd >= 0 && fd < (int)sizeof(watched)) watched[fd] = (unsigned char)matches(path);
}

int open(const char *path, int flags, ...) {
  static int (*real_open)(const char *, int, ...) = NULL;
  if (!real_open) real_open = dlsym(RTLD_NEXT, "open");
  mode_t mode = 0;
  if (flags & O_CREAT) { va_list ap; va_start(ap, flags); mode = va_arg(ap, mode_t); va_end(ap); }
  int fd = (flags & O_CREAT) ? real_open(path, flags, mode) : real_open(path, flags);
  mark(fd, path);
  return fd;
}

int open64(const char *path, int flags, ...) {
  static int (*real_open64)(const char *, int, ...) = NULL;
  if (!real_open64) real_open64 = dlsym(RTLD_NEXT, "open64");
  mode_t mode = 0;
  if (flags & O_CREAT) { va_list ap; va_start(ap, flags); mode = va_arg(ap, mode_t); va_end(ap); }
  int fd = (flags & O_CREAT) ? real_open64(path, flags, mode) : real_open64(path, flags);
  mark(fd, path);
  return fd;
}

ssize_t read(int fd, void *buf, size_t count) {
  static ssize_t (*real_read)(int, void *, size_t) = NULL;
  if (!real_read) real_read = dlsym(RTLD_NEXT, "read");
  ssize_t result = real_read(fd, buf, count);
  if (result > 0 && fd >= 0 && fd < (int)sizeof(watched) && watched[fd]) {
    __atomic_add_fetch(&total, (uint64_t)result, __ATOMIC_RELAXED);
    publish();
  }
  return result;
}

ssize_t pread(int fd, void *buf, size_t count, off_t offset) {
  static ssize_t (*real_pread)(int, void *, size_t, off_t) = NULL;
  if (!real_pread) real_pread = dlsym(RTLD_NEXT, "pread");
  ssize_t result = real_pread(fd, buf, count, offset);
  if (result > 0 && fd >= 0 && fd < (int)sizeof(watched) && watched[fd]) {
    __atomic_add_fetch(&total, (uint64_t)result, __ATOMIC_RELAXED);
    publish();
  }
  return result;
}

ssize_t readv(int fd, const struct iovec *iov, int iovcnt) {
  static ssize_t (*real_readv)(int, const struct iovec *, int) = NULL;
  if (!real_readv) real_readv = dlsym(RTLD_NEXT, "readv");
  ssize_t result = real_readv(fd, iov, iovcnt);
  if (result > 0 && fd >= 0 && fd < (int)sizeof(watched) && watched[fd]) {
    __atomic_add_fetch(&total, (uint64_t)result, __ATOMIC_RELAXED);
    publish();
  }
  return result;
}

int close(int fd) {
  static int (*real_close)(int) = NULL;
  if (!real_close) real_close = dlsym(RTLD_NEXT, "close");
  if (fd >= 0 && fd < (int)sizeof(watched)) watched[fd] = 0;
  return real_close(fd);
}
