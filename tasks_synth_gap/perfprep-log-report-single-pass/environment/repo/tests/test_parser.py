"""Tests for the line parser."""

import os
import tempfile
import unittest
from datetime import datetime

from loglens.parser import Entry, iter_entries, parse_line


class ParseLineTest(unittest.TestCase):
    def test_parses_a_full_line(self):
        entry = parse_line("2026-03-14T09:21:05 worker-3 ERROR queue backlog exceeded 5000\n")
        self.assertEqual(
            entry,
            Entry(datetime(2026, 3, 14, 9, 21, 5), "worker-3", "ERROR", "queue backlog exceeded 5000"),
        )

    def test_message_may_be_empty(self):
        entry = parse_line("2026-03-14T09:21:05 worker-3 INFO")
        self.assertEqual(entry.message, "")

    def test_rejects_bad_timestamp(self):
        self.assertIsNone(parse_line("2026-03-14T99:21:05 worker-3 INFO started"))

    def test_rejects_unknown_level(self):
        self.assertIsNone(parse_line("2026-03-14T09:21:05 worker-3 NOTICE started"))

    def test_rejects_short_line(self):
        self.assertIsNone(parse_line("hello world"))


class IterEntriesTest(unittest.TestCase):
    def setUp(self):
        self.workdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.workdir.cleanup)

    def write(self, text):
        path = os.path.join(self.workdir.name, "app.log")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def test_yields_entries_in_file_order(self):
        path = self.write(
            "2026-03-14T08:00:00 api INFO up\n"
            "2026-03-14T08:00:05 api WARNING slow\n"
        )
        entries = list(iter_entries(path))
        self.assertEqual([e.level for e in entries], ["INFO", "WARNING"])

    def test_skips_blank_and_malformed_lines(self):
        path = self.write(
            "2026-03-14T08:00:00 api INFO up\n"
            "\n"
            "not a log line\n"
            "2026-03-14T08:00:09 api DEBUG tick\n"
        )
        self.assertEqual(len(list(iter_entries(path))), 2)

    def test_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            list(iter_entries(os.path.join(self.workdir.name, "absent.log")))


if __name__ == "__main__":
    unittest.main()
