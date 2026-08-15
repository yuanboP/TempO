"""Checksum service."""

from fixity.workers import WorkerPool


class ChecksumMismatch(Exception):
    """Raised when a file's digest is not the expected value."""

    def __init__(self, path, expected, actual):
        super().__init__("%s: expected %s, got %s" % (path, expected, actual))
        self.path = path
        self.expected = expected
        self.actual = actual


class ChecksumService:
    """Computes and checks file checksums."""

    def __init__(self, pool=None, algorithm="sha256"):
        self.pool = pool if pool is not None else WorkerPool()
        self.algorithm = algorithm

    def verify(self, path, expected=None):
        """Return the file's digest, raising ChecksumMismatch if expected differs."""
        with self.pool.lease() as worker:
            digest = worker.digest(path, self.algorithm)
        if expected is not None and digest != expected:
            raise ChecksumMismatch(path, expected, digest)
        return digest
