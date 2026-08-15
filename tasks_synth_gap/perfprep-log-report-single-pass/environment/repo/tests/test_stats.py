"""Tests for the per-statistic helpers."""

import os
import tempfile
import unittest
from datetime import datetime

from loglens import stats

SAMPLE = (
    "2026-03-14T08:00:00 api INFO listening\n"
    "2026-03-14T08:12:30 auth INFO token issued\n"
    "2026-03-14T09:05:00 api ERROR upstream timed out\n"
    "2026-03-14T09:41:12 billing WARNING retrying invoice\n"
    "2026-03-14T09:59:59 api INFO healthy\n"
    "2026-03-15T02:07:44 auth DEBUG cache warm\n"
)


class StatsTest(unittest.TestCase):
    def setUp(self):
        self.workdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.workdir.cleanup)
        self.path = os.path.join(self.workdir.name, "app.log")
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write(SAMPLE)
        self.empty = os.path.join(self.workdir.name, "empty.log")
        with open(self.empty, "w", encoding="utf-8") as handle:
            handle.write("")

    def test_total_entries(self):
        self.assertEqual(stats.total_entries(self.path), 6)
        self.assertEqual(stats.total_entries(self.empty), 0)

    def test_level_count(self):
        self.assertEqual(stats.level_count(self.path, "INFO"), 3)
        self.assertEqual(stats.level_count(self.path, "CRITICAL"), 0)

    def test_service_names_are_sorted(self):
        self.assertEqual(stats.service_names(self.path), ["api", "auth", "billing"])
        self.assertEqual(stats.service_names(self.empty), [])

    def test_entries_for_service(self):
        self.assertEqual(stats.entries_for_service(self.path, "api"), 3)
        self.assertEqual(stats.entries_for_service(self.path, "search"), 0)

    def test_busiest_hour(self):
        self.assertEqual(stats.busiest_hour(self.path), 9)
        self.assertIsNone(stats.busiest_hour(self.empty))

    def test_busiest_hour_tie_takes_the_smaller_hour(self):
        path = os.path.join(self.workdir.name, "tie.log")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(
                "2026-03-14T04:00:00 api INFO a\n"
                "2026-03-14T04:30:00 api INFO b\n"
                "2026-03-14T11:00:00 api INFO c\n"
                "2026-03-14T11:45:00 api INFO d\n"
                "2026-03-14T20:00:00 api INFO e\n"
            )
        self.assertEqual(stats.busiest_hour(path), 4)

    def test_time_span(self):
        self.assertEqual(
            stats.time_span(self.path),
            (datetime(2026, 3, 14, 8, 0, 0), datetime(2026, 3, 15, 2, 7, 44)),
        )
        self.assertIsNone(stats.time_span(self.empty))


if __name__ == "__main__":
    unittest.main()
