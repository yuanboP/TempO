"""Tests for the command line interface."""

import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from loglens.cli import main

SAMPLE = (
    "2026-03-14T08:00:00 api INFO listening\n"
    "2026-03-14T09:05:00 api ERROR upstream timed out\n"
    "2026-03-14T09:41:12 billing WARNING retrying invoice\n"
)


class CliTest(unittest.TestCase):
    def setUp(self):
        self.workdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.workdir.cleanup)
        self.path = os.path.join(self.workdir.name, "app.log")
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write(SAMPLE)

    def run_cli(self, *argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main(list(argv))
        return code, buffer.getvalue()

    def test_count(self):
        code, out = self.run_cli("count", self.path, "INFO")
        self.assertEqual((code, out), (0, "1\n"))

    def test_service(self):
        code, out = self.run_cli("service", self.path, "api")
        self.assertEqual((code, out), (0, "2\n"))

    def test_services(self):
        code, out = self.run_cli("services", self.path)
        self.assertEqual((code, out), (0, "api\nbilling\n"))

    def test_busiest(self):
        code, out = self.run_cli("busiest", self.path)
        self.assertEqual((code, out), (0, "9\n"))

    def test_sweep(self):
        code, out = self.run_cli("sweep", self.workdir.name)
        self.assertEqual((code, out), (0, "app.log 3 -\n"))


if __name__ == "__main__":
    unittest.main()
