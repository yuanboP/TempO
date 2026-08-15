"""Hash workers and the pool that bounds them."""

import hashlib
import threading
from contextlib import contextmanager

_BUFFER_SIZE = 1 << 20


class HashWorker:
    """Computes file digests with a reusable read buffer."""

    def __init__(self, buffer_size=_BUFFER_SIZE):
        self._buffer = bytearray(buffer_size)
        self._view = memoryview(self._buffer)

    def digest(self, path, algorithm="sha256"):
        """Return the hex digest of the file at path."""
        digester = hashlib.new(algorithm)
        with open(path, "rb") as fh:
            while True:
                count = fh.readinto(self._buffer)
                if not count:
                    break
                digester.update(self._view[:count])
        return digester.hexdigest()


class WorkerPool:
    """Bounded pool of hash workers."""

    def __init__(self, size=4, buffer_size=_BUFFER_SIZE):
        self._buffer_size = buffer_size
        self._slots = threading.Semaphore(size)
        self._lock = threading.Lock()
        self._idle = []

    @contextmanager
    def lease(self):
        """Check a worker out for the duration of the block."""
        worker = self._checkout()
        try:
            yield worker
        finally:
            self._checkin(worker)

    def _checkout(self):
        self._slots.acquire()
        with self._lock:
            if self._idle:
                return self._idle.pop()
        return HashWorker(self._buffer_size)

    def _checkin(self, worker):
        with self._lock:
            self._idle.append(worker)
        self._slots.release()
