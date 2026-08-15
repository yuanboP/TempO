"""Tests for the command line interface."""

import hashlib
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from fixity.cli import main


class CliTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        with open(os.path.join(self.root, "a.txt"), "wb") as fh:
            fh.write(b"one")

    def test_verify_prints_digest(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["verify", os.path.join(self.root, "a.txt")])
        self.assertEqual(code, 0)
        self.assertEqual(
            out.getvalue().strip(), hashlib.sha256(b"one").hexdigest()
        )

    def test_scan_then_check(self):
        manifest = os.path.join(tempfile.mkdtemp(), "manifest.txt")
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["scan", self.root, "--manifest", manifest]), 0)
            self.assertEqual(main(["check", self.root, manifest]), 0)


if __name__ == "__main__":
    unittest.main()
