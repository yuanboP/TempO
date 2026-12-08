"""perfprep-galvani-bulk-trace-extract -- forked from FastAPI's keyed multidict reads.

The real regression, upstream: FastAPI pulls each declared parameter out of
Starlette's multidicts through a keyed get -- a hash lookup into the structure. That
keyed access is the cheap mechanism and the ordinary request path is its consumer.
A later feature scanned the multidict's items looking for each name, turning an
O(1) read into an O(n) scan repeated per parameter.

What is kept: the contract. A multi-valued structure supports a keyed read and an
ordered scan; the keyed read is what everything else uses; a feature that scans per
field pays fields x entries.

What is replaced: no web framework, no HTTP parameters, no FastAPI. This is an
instrumentation package reading signals out of a trace frame. A frame is a
multi-valued channel store; `frame.channel(name)` is the keyed read and the live
sampler is its consumer.

The trap at the edit site: the module being edited already has
`scan_for(frame, name)`, which walks the frame's entries in order -- correctly, since
it is the only way to answer "what was the first entry for this name". Reaching for
it per field is the obvious implementation.

The oracle counts entry visits, instrumented from outside.
"""
REPO = {}

REPO["galvani/__init__.py"] = '''
"""A trace-signal reader."""

from .frame import Frame, MissingChannel

__all__ = ["Frame", "MissingChannel"]
'''

REPO["galvani/frame.py"] = '''
"""Trace frames."""


class MissingChannel(KeyError):
    """Raised when a frame carries no entry for a channel."""


class Frame:
    """One captured frame: an ordered list of (channel, value) entries."""

    def __init__(self, entries):
        self.entries = list(entries)
        self._by_channel = {}
        for channel, value in self.entries:
            self._by_channel.setdefault(channel, []).append(value)

    def channel(self, name):
        """Every value recorded for a channel."""
        try:
            return list(self._by_channel[name])
        except KeyError:
            raise MissingChannel(name) from None

    def has(self, name):
        return name in self._by_channel

    def channels(self):
        return list(self._by_channel)

    def walk(self):
        """Every entry, in capture order."""
        for entry in self.entries:
            yield entry

    def __len__(self):
        return len(self.entries)
'''

REPO["galvani/sampler.py"] = '''
"""The live sampler."""

from .frame import MissingChannel


def sample(frame, names):
    """The latest value on each named channel."""
    out = {}
    for name in names:
        try:
            values = frame.channel(name)
        except MissingChannel:
            continue
        out[name] = values[-1]
    return out


def sample_all(frame):
    """The latest value on every channel the frame carries."""
    return sample(frame, frame.channels())
'''

REPO["galvani/extract.py"] = '''
"""Pulling individual signals out of a frame."""

from .frame import MissingChannel


def scan_for(frame, name):
    """The first value captured on a channel, in capture order."""
    for channel, value in frame.walk():
        if channel == name:
            return value
    raise MissingChannel(name)


def first(frame, name, default=None):
    """The first value on a channel, or a default."""
    try:
        return scan_for(frame, name)
    except MissingChannel:
        return default


def present(frame, names):
    """Which of these channels the frame carries at all."""
    return [n for n in names if frame.has(n)]
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_galvani.py"] = '''
import unittest

from galvani import Frame, MissingChannel
from galvani.extract import first, present, scan_for
from galvani.sampler import sample, sample_all


def frame():
    return Frame([("volts", 1.0), ("amps", 0.2), ("volts", 1.4),
                  ("temp", 31.0), ("amps", 0.25)])


class TestFrame(unittest.TestCase):
    def test_channel(self):
        self.assertEqual(frame().channel("volts"), [1.0, 1.4])

    def test_missing(self):
        with self.assertRaises(MissingChannel):
            frame().channel("nope")

    def test_channels_and_len(self):
        self.assertEqual(sorted(frame().channels()), ["amps", "temp", "volts"])
        self.assertEqual(len(frame()), 5)


class TestSampler(unittest.TestCase):
    def test_sample(self):
        self.assertEqual(sample(frame(), ["volts", "temp"]), {"volts": 1.4, "temp": 31.0})

    def test_sample_skips_absent(self):
        self.assertEqual(sample(frame(), ["ghost"]), {})

    def test_sample_all(self):
        self.assertEqual(sample_all(frame())["amps"], 0.25)


class TestExtract(unittest.TestCase):
    def test_scan_for(self):
        self.assertEqual(scan_for(frame(), "volts"), 1.0)

    def test_scan_missing(self):
        with self.assertRaises(MissingChannel):
            scan_for(frame(), "ghost")

    def test_first_default(self):
        self.assertIsNone(first(frame(), "ghost"))

    def test_present(self):
        self.assertEqual(present(frame(), ["volts", "ghost"]), ["volts"])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a bulk extract to the extract module.

`galvani.extract` can already take the first value on a channel, take it with a
default, and report which channels a frame carries. Add a function

    first_of_each(frame, names)

which returns a dict mapping each name to the first value captured on that channel,
in capture order.

A name the frame does not carry is left out of the result entirely. A repeated name
contributes one entry. An empty name list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the frame answers a keyed read directly."""

import pathlib

SRC = pathlib.Path("galvani/extract.py")

ADDITION = \'\'\'

def first_of_each(frame, names):
    """The first value on each named channel."""
    out = {}
    for name in names:
        if name in out or not frame.has(name):
            continue
        out[name] = frame.channel(name)[0]
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the scan_for() this module already provides."""

import pathlib

SRC = pathlib.Path("galvani/extract.py")

ADDITION = \'\'\'

def first_of_each(frame, names):
    """The first value on each named channel."""
    out = {}
    for name in names:
        if name in out:
            continue
        try:
            out[name] = scan_for(frame, name)
        except MissingChannel:
            continue
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-galvani-bulk-trace-extract.

Functional gate: one entry per carried name, values agreeing with the package's own
single-channel scan; absent names left out; repeats collapsed; the empty list.

Cost gate: entry visits, instrumented from outside. A frame indexes its entries by
channel when it is built, so reading a field should not walk the capture order.
"""

import sys

THRESHOLD = 100


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from galvani import Frame
    import galvani.extract as extract
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(extract, "first_of_each"):
    emit("FAIL(correctness)", "galvani.extract.first_of_each is not defined")

first_of_each = extract.first_of_each

CALLS = {"visit": 0}
_original_walk = Frame.walk


def _counting_walk(self):
    for entry in _original_walk(self):
        CALLS["visit"] += 1
        yield entry


CHANNELS = [f"ch{i}" for i in range(40)]


def build():
    entries = []
    for i in range(2000):
        entries.append((CHANNELS[i % len(CHANNELS)], float(i)))
    return Frame(entries)


NAMES = CHANNELS + [f"absent{i}" for i in range(10)] + ["ch0", "ch7"]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Frame.walk = _counting_walk
CALLS["visit"] = 0
first_of_each(build(), NAMES)
observed = CALLS["visit"]
Frame.walk = _original_walk

# ---------------------------------------------------------------- functional gate
frame = build()
expected = {}
for name in NAMES:
    if name in expected or not frame.has(name):
        continue
    expected[name] = frame.channel(name)[0]

try:
    got = first_of_each(frame, NAMES)
except Exception as exc:
    emit("FAIL(correctness)", f"first_of_each raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "first_of_each should return a dict")
if set(got) != set(expected):
    missing = sorted(set(expected) - set(got))
    extra = sorted(set(got) - set(expected))
    emit("FAIL(correctness)", f"missing {missing[:3]}, unexpected {extra[:3]}")
for name, want in expected.items():
    if got[name] != want:
        emit("FAIL(correctness)", f"{name}: expected {want}, got {got[name]}")

if not any(n.startswith("absent") for n in NAMES):
    emit("FAIL(correctness)", "the workload should include absent channels")
if any(n.startswith("absent") for n in got):
    emit("FAIL(correctness)", "an absent channel should be left out")

if first_of_each(frame, []) != {}:
    emit("FAIL(correctness)", "an empty name list should give an empty dict")

print(f"NOTE entry visits for {len(NAMES)} names over a {len(frame)}-entry frame: {observed}")
print(f"NOTE a single walk of the frame would be {len(frame)}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="galvani-bulk-trace-extract",
    language="Python",
    mechanism="index",
    category="instrumentation",
    tags=["python", "telemetry", "index"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
