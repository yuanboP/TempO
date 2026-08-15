"""Tests for scan_tree."""

import hashlib
import os
import tempfile
import unittest

from fixity.scan import scan_tree
from fixity.service import ChecksumService


class ScanTreeTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, "sub"))
        with open(os.path.join(self.root, "a.txt"), "wb") as fh:
            fh.write(b"one")
        with open(os.path.join(self.root, "sub", "b.txt"), "wb") as fh:
            fh.write(b"two")

    def test_scan_lists_every_file(self):
        entries = scan_tree(ChecksumService(), self.root)
        self.assertEqual(set(entries), {"a.txt", os.path.join("sub", "b.txt")})

    def test_scan_digests_match_content(self):
        entries = scan_tree(ChecksumService(), self.root)
        self.assertEqual(entries["a.txt"], hashlib.sha256(b"one").hexdigest())

    def test_scan_empty_directory(self):
        empty = tempfile.mkdtemp()
        self.assertEqual(scan_tree(ChecksumService(), empty), {})


if __name__ == "__main__":
    unittest.main()
