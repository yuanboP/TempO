"""Tests for the feed framework and the nightly sweep."""

import os
import tempfile
import unittest
from datetime import datetime

from loglens.feed import Feed, Probe
from loglens.nightly import ErrorStreak, RetentionGauge, sweep
from loglens.parser import Entry


def entry(hour, service, level):
    return Entry(datetime(2026, 3, 14, hour, 0, 0), service, level, "msg")


class Last(Probe):
    def __init__(self):
        self._last = None

    def see(self, item):
        self._last = item

    def result(self):
        return self._last


class FeedTest(unittest.TestCase):
    def test_every_probe_sees_every_entry(self):
        first, second = Last(), Last()
        got = Feed([first, second]).drain([entry(8, "api", "INFO"), entry(9, "api", "DEBUG")])
        self.assertEqual(got, [entry(9, "api", "DEBUG"), entry(9, "api", "DEBUG")])

    def test_drain_of_nothing_still_reports(self):
        self.assertEqual(Feed([Last()]).drain([]), [None])


class ErrorStreakTest(unittest.TestCase):
    def test_flags_three_errors_in_a_row(self):
        probe = ErrorStreak()
        for level in ("ERROR", "CRITICAL", "ERROR"):
            probe.see(entry(8, "api", level))
        self.assertEqual(probe.result(), ["api"])

    def test_an_ordinary_entry_breaks_the_run(self):
        probe = ErrorStreak()
        for level in ("ERROR", "ERROR", "INFO", "ERROR"):
            probe.see(entry(8, "api", level))
        self.assertEqual(probe.result(), [])


class SweepTest(unittest.TestCase):
    def test_sweep_reports_each_log_file(self):
        with tempfile.TemporaryDirectory() as logdir:
            with open(os.path.join(logdir, "app.log.1"), "w", encoding="utf-8") as handle:
                handle.write(
                    "2026-03-14T08:00:00 api ERROR boom\n"
                    "2026-03-14T08:00:01 api ERROR boom\n"
                    "2026-03-14T08:00:02 api ERROR boom\n"
                )
            with open(os.path.join(logdir, "notes.txt"), "w", encoding="utf-8") as handle:
                handle.write("not a log\n")
            status = sweep(logdir)
        self.assertEqual(list(status), ["app.log.1"])
        self.assertEqual(status["app.log.1"]["flagged"], ["api"])
        self.assertEqual(status["app.log.1"]["entries"], 3)
        self.assertEqual(status["app.log.1"]["newest"], datetime(2026, 3, 14, 8, 0, 2))


class RetentionGaugeTest(unittest.TestCase):
    def test_tracks_volume_and_newest(self):
        probe = RetentionGauge()
        probe.see(entry(9, "api", "INFO"))
        probe.see(entry(7, "api", "INFO"))
        self.assertEqual(probe.result(), {"entries": 2, "newest": datetime(2026, 3, 14, 9, 0, 0)})


if __name__ == "__main__":
    unittest.main()
