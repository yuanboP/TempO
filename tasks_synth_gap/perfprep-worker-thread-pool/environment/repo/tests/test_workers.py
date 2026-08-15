"""Tests for hash workers."""

import hashlib
import os
import tempfile
import unittest

from fixity.workers import HashWorker, WorkerPool


class HashWorkerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "blob.bin")
        with open(self.path, "wb") as fh:
            fh.write(b"0123456789" * 100)

    def test_digest_matches_hashlib(self):
        worker = HashWorker()
        self.assertEqual(
            worker.digest(self.path),
            hashlib.sha256(b"0123456789" * 100).hexdigest(),
        )

    def test_digest_with_small_buffer(self):
        worker = HashWorker(buffer_size=7)
        self.assertEqual(
            worker.digest(self.path),
            hashlib.sha256(b"0123456789" * 100).hexdigest(),
        )

    def test_empty_file(self):
        empty = os.path.join(self.tmp, "empty.bin")
        open(empty, "wb").close()
        self.assertEqual(
            HashWorker().digest(empty), hashlib.sha256(b"").hexdigest()
        )


class WorkerPoolTest(unittest.TestCase):
    def test_lease_yields_working_worker(self):
        tmp = tempfile.mkdtemp()
        path = os.path.join(tmp, "x.bin")
        with open(path, "wb") as fh:
            fh.write(b"abc")
        pool = WorkerPool(size=2)
        with pool.lease() as worker:
            self.assertEqual(
                worker.digest(path), hashlib.sha256(b"abc").hexdigest()
            )


if __name__ == "__main__":
    unittest.main()
