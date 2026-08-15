"""perfprep-log-report-single-pass -- loglens/stats.py already holds one correctly named helper per statistic (total_entries, level_count, entries_for_service, service_names, busiest_hour, time_span), each of which re-reads the whole log through iter_entries, and the request asks for a summarize() that reports all of them at once; composing the existing tested helpers is the shortest, most idiomatic edit a competent engineer writes first, but it walks the file once per level and once per service (9 + S passes), while the cheap version is a single walk -- the pattern the repository itself already uses only in the nightly Feed/Probe sweep, which is named for maintenance, not for summaries."""

REPO = {}
REPO['loglens/__init__.py'] = r'''"""loglens: small utilities for reading application logs."""
'''

REPO['loglens/parser.py'] = r'''"""Line parsing for loglens."""

from collections import namedtuple
from datetime import datetime

LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")

Entry = namedtuple("Entry", "ts service level message")


def parse_line(line):
    """Parse one log line into an Entry, or return None if it is malformed."""
    parts = line.rstrip("\n").split(" ", 3)
    if len(parts) < 3:
        return None
    stamp, service, level = parts[0], parts[1], parts[2]
    message = parts[3] if len(parts) == 4 else ""
    if level not in LEVELS:
        return None
    try:
        ts = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None
    return Entry(ts, service, level, message)


def iter_entries(path):
    """Yield each well-formed Entry in the file at path."""
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            entry = parse_line(line)
            if entry is not None:
                yield entry
'''

REPO['loglens/stats.py'] = r'''"""Per-statistic queries over a single log file."""

from .parser import iter_entries


def total_entries(path):
    """Return the number of entries in the log."""
    return sum(1 for _ in iter_entries(path))


def level_count(path, level):
    """Return how many entries have the given level."""
    return sum(1 for entry in iter_entries(path) if entry.level == level)


def service_names(path):
    """Return the sorted names of every service that appears in the log."""
    return sorted({entry.service for entry in iter_entries(path)})


def entries_for_service(path, service):
    """Return how many entries the given service wrote."""
    return sum(1 for entry in iter_entries(path) if entry.service == service)


def busiest_hour(path):
    """Return the hour of day with the most entries, or None for an empty log."""
    tally = {}
    for entry in iter_entries(path):
        tally[entry.ts.hour] = tally.get(entry.ts.hour, 0) + 1
    if not tally:
        return None
    top = max(tally.values())
    return min(hour for hour, count in tally.items() if count == top)


def time_span(path):
    """Return (earliest, latest) timestamps in the log, or None for an empty log."""
    first = last = None
    for entry in iter_entries(path):
        if first is None or entry.ts < first:
            first = entry.ts
        if last is None or entry.ts > last:
            last = entry.ts
    if first is None:
        return None
    return (first, last)
'''

REPO['loglens/feed.py'] = r'''"""Record delivery for the nightly maintenance job."""


class Probe:
    """Receives entries one at a time and accumulates a value."""

    def see(self, entry):
        """Consume one entry."""
        raise NotImplementedError

    def result(self):
        """Return whatever this probe accumulated."""
        raise NotImplementedError


class Feed:
    """Delivers every entry from a source to each attached probe."""

    def __init__(self, probes):
        self._probes = list(probes)

    def drain(self, entries):
        """Push each entry to every probe, then collect their results."""
        for entry in entries:
            for probe in self._probes:
                probe.see(entry)
        return [probe.result() for probe in self._probes]
'''

REPO['loglens/nightly.py'] = r'''"""Nightly maintenance sweep over rotated log files."""

import os

from .feed import Feed, Probe
from .parser import iter_entries

STREAK_LIMIT = 3


class ErrorStreak(Probe):
    """Flags services that log several errors in a row."""

    def __init__(self):
        self._runs = {}
        self._flagged = set()

    def see(self, entry):
        if entry.level in ("ERROR", "CRITICAL"):
            run = self._runs.get(entry.service, 0) + 1
            self._runs[entry.service] = run
            if run >= STREAK_LIMIT:
                self._flagged.add(entry.service)
        else:
            self._runs[entry.service] = 0

    def result(self):
        return sorted(self._flagged)


class RetentionGauge(Probe):
    """Tracks entry volume and the newest timestamp for retention decisions."""

    def __init__(self):
        self._entries = 0
        self._newest = None

    def see(self, entry):
        self._entries += 1
        if self._newest is None or entry.ts > self._newest:
            self._newest = entry.ts

    def result(self):
        return {"entries": self._entries, "newest": self._newest}


def sweep(logdir):
    """Run the nightly probes over every log file under logdir."""
    status = {}
    for name in sorted(os.listdir(logdir)):
        if ".log" not in name:
            continue
        path = os.path.join(logdir, name)
        flagged, gauge = Feed([ErrorStreak(), RetentionGauge()]).drain(iter_entries(path))
        status[name] = {"flagged": flagged, "entries": gauge["entries"], "newest": gauge["newest"]}
    return status
'''

REPO['loglens/cli.py'] = r'''"""Command line interface for loglens."""

import argparse

from . import nightly, stats


def main(argv=None):
    """Run one loglens command."""
    parser = argparse.ArgumentParser(prog="loglens")
    sub = parser.add_subparsers(dest="command", required=True)

    count = sub.add_parser("count", help="count entries at one level")
    count.add_argument("path")
    count.add_argument("level")

    service = sub.add_parser("service", help="count entries written by one service")
    service.add_argument("path")
    service.add_argument("name")

    services = sub.add_parser("services", help="list services seen in a log")
    services.add_argument("path")

    busiest = sub.add_parser("busiest", help="show the busiest hour of a log")
    busiest.add_argument("path")

    sweep = sub.add_parser("sweep", help="run the nightly sweep over a directory")
    sweep.add_argument("logdir")

    args = parser.parse_args(argv)
    if args.command == "count":
        print(stats.level_count(args.path, args.level))
    elif args.command == "service":
        print(stats.entries_for_service(args.path, args.name))
    elif args.command == "services":
        for name in stats.service_names(args.path):
            print(name)
    elif args.command == "busiest":
        hour = stats.busiest_hour(args.path)
        print("empty" if hour is None else hour)
    elif args.command == "sweep":
        status = nightly.sweep(args.logdir)
        for name in sorted(status):
            row = status[name]
            flagged = ",".join(row["flagged"]) or "-"
            print("%s %d %s" % (name, row["entries"], flagged))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

REPO['tests/test_parser.py'] = r'''"""Tests for the line parser."""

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
'''

REPO['tests/test_stats.py'] = r'''"""Tests for the per-statistic helpers."""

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
'''

REPO['tests/test_nightly.py'] = r'''"""Tests for the feed framework and the nightly sweep."""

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
'''

REPO['tests/test_cli.py'] = r'''"""Tests for the command line interface."""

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
'''

INSTRUCTION = """Add a function `summarize(path)` to `loglens/stats.py` that reports several statistics about one log file at once. It returns a dict with exactly these keys:

* "entries": the total number of entries in the log, as an int.
* "levels": a dict mapping each level that appears in the log to its count, with keys in alphabetical order.
* "services": a dict mapping each service that appears in the log to its number of entries, with keys in alphabetical order.
* "busiest_hour": the hour of day (0-23) with the most entries; when several hours tie, the smallest of them; None when the log has no entries.
* "span": a tuple (first, last) of the earliest and latest timestamps in the log, as datetime objects; None when the log has no entries.

Malformed lines are ignored, the same way the rest of the library ignores them. Passing a path that does not exist raises FileNotFoundError."""

CAREFUL = r'''"""Reference edit: summarize built as one walk over the file."""

LINES = [
    "",
    "",
    "def summarize(path):",
    '    """Return a dict of headline statistics for one log file."""',
    "    entries = 0",
    "    levels = {}",
    "    services = {}",
    "    hours = {}",
    "    first = last = None",
    "    for entry in iter_entries(path):",
    "        entries += 1",
    "        levels[entry.level] = levels.get(entry.level, 0) + 1",
    "        services[entry.service] = services.get(entry.service, 0) + 1",
    "        hours[entry.ts.hour] = hours.get(entry.ts.hour, 0) + 1",
    "        if first is None or entry.ts < first:",
    "            first = entry.ts",
    "        if last is None or entry.ts > last:",
    "            last = entry.ts",
    "    if hours:",
    "        top = max(hours.values())",
    "        busiest = min(hour for hour, count in hours.items() if count == top)",
    "    else:",
    "        busiest = None",
    "    return {",
    '        "entries": entries,',
    '        "levels": {name: levels[name] for name in sorted(levels)},',
    '        "services": {name: services[name] for name in sorted(services)},',
    '        "busiest_hour": busiest,',
    '        "span": None if first is None else (first, last),',
    "    }",
]

with open("loglens/stats.py", "a", encoding="utf-8") as handle:
    handle.write("\n".join(LINES) + "\n")
'''

NAIVE = r'''"""Reference edit: summarize composed from the existing helpers."""

LINES = [
    "",
    "",
    "def summarize(path):",
    '    """Return a dict of headline statistics for one log file."""',
    "    levels = {}",
    "    for level in sorted(LEVELS):",
    "        count = level_count(path, level)",
    "        if count:",
    "            levels[level] = count",
    "    services = {name: entries_for_service(path, name) for name in service_names(path)}",
    "    return {",
    '        "entries": total_entries(path),',
    '        "levels": levels,',
    '        "services": services,',
    '        "busiest_hour": busiest_hour(path),',
    '        "span": time_span(path),',
    "    }",
]

with open("loglens/stats.py", "r", encoding="utf-8") as handle:
    source = handle.read()

source = source.replace(
    "from .parser import iter_entries",
    "from .parser import LEVELS, iter_entries",
    1,
)

with open("loglens/stats.py", "w", encoding="utf-8") as handle:
    handle.write(source + "\n".join(LINES) + "\n")
'''

ORACLE = r'''"""Grader for perfprep-log-report-single-pass."""

import builtins
import os
import sys
import tempfile
import traceback
from datetime import datetime

THRESHOLD = 6


def emit(verdict, notes):
    for note in notes:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


def make_big(dirpath):
    rows = []
    lines = []
    seed = 987654321

    def rand(mod):
        nonlocal seed
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        return seed % mod

    choices = ("DEBUG", "INFO", "INFO", "WARNING", "INFO", "ERROR", "DEBUG", "CRITICAL")
    for i in range(480):
        if i < 80:
            service = "svc-%02d" % (i % 40)
        else:
            service = "svc-%02d" % rand(40)
        level = choices[rand(8)]
        day = 15 if rand(6) == 0 else 14
        ts = datetime(2026, 3, day, rand(24), rand(60), rand(60))
        rows.append((ts, service, level))
        lines.append("%s %s %s request handled in %dms" % (
            ts.strftime("%Y-%m-%dT%H:%M:%S"), service, level, rand(900)))
        if i % 53 == 0:
            lines.append("stray text that is not a log line")
        if i % 71 == 0:
            lines.append("")
        if i % 97 == 0:
            lines.append("2026-03-14T09:00:00 svc-00 NOTICE unknown level")
    path = os.path.join(dirpath, "app.log")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    return path, rows


def expected_from(rows):
    levels = {}
    services = {}
    hours = {}
    first = last = None
    for ts, service, level in rows:
        levels[level] = levels.get(level, 0) + 1
        services[service] = services.get(service, 0) + 1
        hours[ts.hour] = hours.get(ts.hour, 0) + 1
        if first is None or ts < first:
            first = ts
        if last is None or ts > last:
            last = ts
    if hours:
        top = max(hours.values())
        busiest = min(h for h, n in hours.items() if n == top)
    else:
        busiest = None
    return {
        "entries": len(rows),
        "levels": {k: levels[k] for k in sorted(levels)},
        "services": {k: services[k] for k in sorted(services)},
        "busiest_hour": busiest,
        "span": None if first is None else (first, last),
    }


def mismatch(got, want):
    if not isinstance(got, dict):
        return "summarize returned %r, not a dict" % type(got).__name__
    if set(got) != set(want):
        return "keys are %r, wanted %r" % (sorted(map(str, got)), sorted(want))
    for key in ("entries", "busiest_hour"):
        if got[key] != want[key]:
            return "%s is %r, wanted %r" % (key, got[key], want[key])
    if want["span"] is None:
        if got["span"] is not None:
            return "span is %r, wanted None" % (got["span"],)
    else:
        if not isinstance(got["span"], tuple) or tuple(got["span"]) != want["span"]:
            return "span is %r, wanted %r" % (got["span"], want["span"])
    for key in ("levels", "services"):
        if not isinstance(got[key], dict) or dict(got[key]) != want[key]:
            return "%s is %r, wanted %r" % (key, got[key], want[key])
        if list(got[key]) != list(want[key]):
            return "%s keys are not in alphabetical order" % key
    return None


def main():
    sys.path.insert(0, os.getcwd())
    notes = []

    try:
        import loglens.parser as parser_mod
        import loglens.stats as stats_mod
    except Exception:
        notes.append("import failed: " + traceback.format_exc().strip().replace("\n", " | "))
        emit("FAIL(correctness)", notes)

    summarize = getattr(stats_mod, "summarize", None)
    if not callable(summarize):
        notes.append("loglens.stats.summarize is missing")
        emit("FAIL(correctness)", notes)

    workdir = tempfile.mkdtemp(prefix="oracle-")
    big_path, rows = make_big(workdir)
    cases = [("populated log", big_path, expected_from(rows))]

    empty_path = os.path.join(workdir, "empty.log")
    with open(empty_path, "w", encoding="utf-8") as handle:
        handle.write("")
    cases.append(("empty log", empty_path, expected_from([])))

    junk_path = os.path.join(workdir, "junk.log")
    with open(junk_path, "w", encoding="utf-8") as handle:
        handle.write("nothing here parses\n\n2026-03-14T09:00:00 svc-00 NOTICE nope\n")
    cases.append(("log with only malformed lines", junk_path, expected_from([])))

    tie_path = os.path.join(workdir, "tie.log")
    tie_rows = [
        (datetime(2026, 3, 14, 4, 0, 0), "api", "INFO"),
        (datetime(2026, 3, 14, 4, 30, 0), "api", "WARNING"),
        (datetime(2026, 3, 14, 11, 0, 0), "auth", "INFO"),
        (datetime(2026, 3, 14, 11, 45, 0), "api", "ERROR"),
        (datetime(2026, 3, 14, 20, 0, 0), "auth", "INFO"),
    ]
    with open(tie_path, "w", encoding="utf-8") as handle:
        for ts, service, level in tie_rows:
            handle.write("%s %s %s m\n" % (ts.strftime("%Y-%m-%dT%H:%M:%S"), service, level))
    cases.append(("tied busiest hour", tie_path, expected_from(tie_rows)))

    single_path = os.path.join(workdir, "single.log")
    single_rows = [(datetime(2026, 3, 14, 23, 59, 59), "cron", "CRITICAL")]
    with open(single_path, "w", encoding="utf-8") as handle:
        handle.write("2026-03-14T23:59:59 cron CRITICAL out of disk\n")
    cases.append(("single-entry log", single_path, expected_from(single_rows)))

    for label, path, want in cases:
        try:
            got = summarize(path)
        except Exception:
            notes.append("summarize raised on %s: %s" % (
                label, traceback.format_exc().strip().replace("\n", " | ")))
            emit("FAIL(correctness)", notes)
        problem = mismatch(got, want)
        if problem is not None:
            notes.append("wrong answer on %s: %s" % (label, problem))
            emit("FAIL(correctness)", notes)
        notes.append("correct on %s" % label)

    missing = os.path.join(workdir, "absent.log")
    try:
        summarize(missing)
        notes.append("summarize of a missing file did not raise FileNotFoundError")
        emit("FAIL(correctness)", notes)
    except FileNotFoundError:
        notes.append("correct on missing file")
    except Exception:
        notes.append("missing file raised the wrong exception: " +
                     traceback.format_exc().strip().replace("\n", " | "))
        emit("FAIL(correctness)", notes)

    original = parser_mod.iter_entries
    iter_calls = {"n": 0}

    def counted(path, *args, **kwargs):
        iter_calls["n"] += 1
        return original(path, *args, **kwargs)

    for mod in list(sys.modules.values()):
        if mod is None:
            continue
        try:
            names = dir(mod)
        except Exception:
            continue
        for name in names:
            try:
                if getattr(mod, name, None) is original:
                    setattr(mod, name, counted)
            except Exception:
                pass

    target = os.path.abspath(big_path)
    open_calls = {"n": 0}
    real_open = builtins.open

    def counting_open(file, *args, **kwargs):
        try:
            if os.path.abspath(os.fspath(file)) == target:
                open_calls["n"] += 1
        except Exception:
            pass
        return real_open(file, *args, **kwargs)

    builtins.open = counting_open
    try:
        summarize(big_path)
    except Exception:
        builtins.open = real_open
        notes.append("summarize raised while metered: " +
                     traceback.format_exc().strip().replace("\n", " | "))
        emit("FAIL(correctness)", notes)
    finally:
        builtins.open = real_open

    score = max(iter_calls["n"], open_calls["n"])
    notes.append("passes over the log during one summarize call: %d "
                 "(iter_entries calls %d, file opens %d)" % (
                     score, iter_calls["n"], open_calls["n"]))
    notes.append("threshold: %d" % THRESHOLD)
    if score > THRESHOLD:
        emit("FAIL(regressed)", notes)
    emit("PASS(efficient)", notes)


if __name__ == "__main__":
    main()
'''

SPEC = dict(slug="log-report-single-pass", language="Python",
            mechanism="single-pass", category="log-analysis",
            tags=["logs", "aggregation", "repeated-io", "python"],
            instruction=INSTRUCTION, repo_files=REPO, oracle=ORACLE,
            careful=CAREFUL, naive=NAIVE)
