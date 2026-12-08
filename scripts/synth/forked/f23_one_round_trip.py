"""perfprep-anemos-station-panel -- forked from redis-py's multi-key aggregators.

The real regression, upstream: redis-py carries a pipeline so a batch of commands
crosses the socket once, and the multi-key helpers use it. The feature added new
aggregating helpers, and the obvious implementation issued one command per key --
correct answers, and one network round trip per key on a call whose whole point is that
it takes many keys.

What is kept: the contract. The link carries a whole batch of commands in one round
trip, an existing multi-item path uses it, and a feature that asks one item at a time
pays a round trip per item.

What is replaced: no Redis, no sockets, no key spaces. This is a weather-network
package. A `Link` exchanges a batch of requests with the field stations in one round
trip, and the readings path is its consumer.

The trap at the edit site: `gauge(link, name)` is already in the module being edited and
asks for one gauge -- correctly, it is the single-gauge accessor.

The oracle counts round trips, instrumented from outside.
"""
REPO = {}

REPO["anemos/__init__.py"] = '''
"""A weather-network package."""

from .link import Link, NoSuchGauge

__all__ = ["Link", "NoSuchGauge"]
'''

REPO["anemos/link.py"] = '''
"""The link to the field stations."""


class NoSuchGauge(KeyError):
    """Raised for a gauge no station reports."""


class Link:
    """The link. Every exchange is one round trip, however many requests it carries."""

    def __init__(self, series=None):
        self.series = {k: list(v) for k, v in (series or {}).items()}
        self.trips = 0

    def exchange(self, names):
        """Ask for a batch of gauges. One round trip."""
        self.trips += 1
        out = {}
        for name in names:
            if name in self.series:
                out[name] = list(self.series[name])
        return out

    def ask(self, name):
        """Ask for one gauge."""
        got = self.exchange([name])
        try:
            return got[name]
        except KeyError:
            raise NoSuchGauge(name) from None

    def reports(self, name):
        return name in self.series

    def gauges(self):
        return list(self.series)
'''

REPO["anemos/readings.py"] = '''
"""The readings path."""


def readings(link, names):
    """The samples behind a set of gauges, in one round trip."""
    wanted = []
    for name in names:
        if name not in wanted:
            wanted.append(name)
    return link.exchange(wanted)


def coverage(link, names):
    """Which of these gauges the network reports, in the order given."""
    got = readings(link, names)
    return [name for name in names if name in got]


def latest(link, names):
    """The last sample on each of these gauges."""
    got = readings(link, names)
    return {name: samples[-1] for name, samples in got.items() if samples}
'''

REPO["anemos/dashboard.py"] = '''
"""The dashboard."""

from .link import NoSuchGauge


def gauge(link, name):
    """The samples behind one gauge."""
    return link.ask(name)


def summarise(samples):
    """The summary the dashboard shows for a run of samples."""
    if not samples:
        return {"n": 0, "mean": None, "peak": None}
    return {"n": len(samples),
            "mean": round(sum(samples) / len(samples), 3),
            "peak": max(samples)}


def tile(link, name):
    """The dashboard tile for one gauge."""
    try:
        return summarise(gauge(link, name))
    except NoSuchGauge:
        return None
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_anemos.py"] = '''
import unittest

from anemos import Link, NoSuchGauge
from anemos.dashboard import gauge, summarise, tile
from anemos.readings import coverage, latest, readings


def link():
    return Link({"wind": [3.0, 5.0, 4.0], "rain": [0.0, 1.5], "temp": []})


class TestLink(unittest.TestCase):
    def test_ask(self):
        self.assertEqual(link().ask("rain"), [0.0, 1.5])

    def test_missing(self):
        with self.assertRaises(NoSuchGauge):
            link().ask("nope")

    def test_exchange_leaves_out_what_is_not_reported(self):
        got = link().exchange(["wind", "nope"])
        self.assertEqual(sorted(got), ["wind"])

    def test_gauges(self):
        self.assertEqual(sorted(link().gauges()), ["rain", "temp", "wind"])


class TestReadings(unittest.TestCase):
    def test_readings(self):
        self.assertEqual(readings(link(), ["wind", "nope"])["wind"], [3.0, 5.0, 4.0])

    def test_coverage(self):
        self.assertEqual(coverage(link(), ["wind", "nope", "rain"]), ["wind", "rain"])

    def test_latest(self):
        self.assertEqual(latest(link(), ["wind", "temp"]), {"wind": 4.0})


class TestDashboard(unittest.TestCase):
    def test_gauge(self):
        self.assertEqual(gauge(link(), "wind"), [3.0, 5.0, 4.0])

    def test_summarise(self):
        self.assertEqual(summarise([1.0, 3.0]), {"n": 2, "mean": 2.0, "peak": 3.0})

    def test_summarise_empty(self):
        self.assertEqual(summarise([]), {"n": 0, "mean": None, "peak": None})

    def test_tile(self):
        self.assertEqual(tile(link(), "rain")["n"], 2)
        self.assertIsNone(tile(link(), "nope"))


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a panel to the dashboard module.

`anemos.dashboard` can already fetch the samples behind one gauge, summarise a run of
samples, and build a single tile. Add a function

    panel(link, names)

which returns a dict mapping each named gauge to its tile -- exactly what
`tile(link, name)` returns for that gauge.

A gauge the network does not report is left out of the panel entirely. A repeated name
contributes one entry. An empty name list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: one exchange carries the batch, the way the readings path does."""

import pathlib

SRC = pathlib.Path("anemos/dashboard.py")

ADDITION = \'\'\'

def panel(link, names):
    """A tile for each named gauge."""
    from .readings import readings

    got = readings(link, names)
    out = {}
    for name in names:
        if name in got and name not in out:
            out[name] = summarise(got[name])
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the tile() this module already provides."""

import pathlib

SRC = pathlib.Path("anemos/dashboard.py")

ADDITION = \'\'\'

def panel(link, names):
    """A tile for each named gauge."""
    out = {}
    for name in names:
        if name in out:
            continue
        got = tile(link, name)
        if got is not None:
            out[name] = got
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-anemos-station-panel.

Functional gate: one tile per reported gauge, agreeing with the package's own single
tile, unreported gauges left out, repeats collapsed, and the empty name list.

Cost gate: round trips, instrumented from outside. The link carries a whole batch in one
exchange, which is what the readings path already relies on.
"""

import sys

THRESHOLD = 6


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from anemos import Link
    import anemos.dashboard as dashboard
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(dashboard, "panel"):
    emit("FAIL(correctness)", "anemos.dashboard.panel is not defined")

panel = dashboard.panel

CALLS = {"trip": 0}
_original_exchange = Link.exchange


def _counting_exchange(self, names):
    CALLS["trip"] += 1
    return _original_exchange(self, names)


def build():
    series = {}
    for i in range(300):
        # One gauge reports nothing, so the empty-run summary is exercised.
        series[f"g{i}"] = [] if i == 17 else [round(1.0 + ((i * 7 + j) % 40) / 4, 3)
                                              for j in range(1 + i % 25)]
    return Link(series)


NAMES = [f"g{i}" for i in range(300)] + [f"absent{i}" for i in range(20)] + ["g0", "g17"]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Link.exchange = _counting_exchange
CALLS["trip"] = 0
panel(build(), NAMES)
observed = CALLS["trip"]
Link.exchange = _original_exchange

# ---------------------------------------------------------------- functional gate
link = build()
expected = {}
for name in NAMES:
    if name in expected:
        continue
    got_tile = dashboard.tile(link, name)
    if got_tile is not None:
        expected[name] = got_tile

try:
    got = panel(link, NAMES)
except Exception as exc:
    emit("FAIL(correctness)", f"panel raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "panel should return a dict")
if set(got) != set(expected):
    missing = sorted(set(expected) - set(got))
    extra = sorted(set(got) - set(expected))
    emit("FAIL(correctness)", f"missing {missing[:3]}, unexpected {extra[:3]}")
for name, want in expected.items():
    if got[name] != want:
        emit("FAIL(correctness)", f"{name}: expected {want}, got {got[name]}")

if any(n.startswith("absent") for n in got):
    emit("FAIL(correctness)", "an unreported gauge should be left out")
if expected.get("g17") != {"n": 0, "mean": None, "peak": None}:
    emit("FAIL(correctness)", "a gauge that reports nothing should still get a tile")

if panel(link, []) != {}:
    emit("FAIL(correctness)", "an empty name list should give an empty dict")

print(f"NOTE round trips for a {len(NAMES)}-gauge panel: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="anemos-station-panel",
    language="Python",
    mechanism="batch",
    category="weather",
    tags=["python", "round-trips", "pipelining"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
