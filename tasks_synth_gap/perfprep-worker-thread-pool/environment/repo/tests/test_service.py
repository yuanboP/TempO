"""Tests for ChecksumService."""

import hashlib
import os
import tempfile
import unittest

from fixity.service import ChecksumMismatch, ChecksumService


class ChecksumServiceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "data.bin")
        with open(self.path, "wb") as fh:
            fh.write(b"hello world")
        self.digest = hashlib.sha256(b"hello world").hexdigest()

    def test_verify_returns_digest(self):
        service = ChecksumService()
        self.assertEqual(service.verify(self.path), self.digest)

    def test_verify_accepts_matching_expected(self):
        service = ChecksumService()
        self.assertEqual(service.verify(self.path, self.digest), self.digest)

    def test_verify_raises_on_mismatch(self):
        service = ChecksumService()
        with self.assertRaises(ChecksumMismatch):
            service.verify(self.path, "0" * 64)

    def test_missing_file_raises(self):
        service = ChecksumService()
        with self.assertRaises(FileNotFoundError):
            service.verify(os.path.join(self.tmp, "nope.bin"))

    def test_alternate_algorithm(self):
        service = ChecksumService(algorithm="md5")
        self.assertEqual(
            service.verify(self.path), hashlib.md5(b"hello world").hexdigest()
        )


if __name__ == "__main__":
    unittest.main()
