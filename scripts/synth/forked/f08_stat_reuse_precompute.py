"""perfprep-grainstore-sync-manifest -- forked from cpp-httplib's static-file stat.

The real regression, upstream: cpp-httplib's static path already stats every
candidate file, keeping a FileStat so the mount-point dispatcher can tell a servable
regular file from a directory. A later feature (HTTP validators -- ETag and
Last-Modified) stat'ed the file again per request instead of reading the stat the
dispatcher had already taken.

What is kept: the contract. A structure is populated by an expensive syscall when an
entry is admitted, and it already carries what a new feature needs; the new feature
takes the syscall again per item.

What is replaced: no HTTP, no file serving, no C++. This is a grain-store package
tracking bins in a silo. Admitting a bin probes it (a slow physical measurement) and
records the reading; the capacity report is the consumer.

The trap at the edit site: `probe(silo, bin_id)` is one line in the module being
edited and takes a fresh reading.

The oracle counts probes, instrumented from outside.
"""
REPO = {}

REPO["grainstore/__init__.py"] = '''
"""A grain-silo bin tracker."""

from .silo import Silo, UnknownBin
from .sensing import Reading

__all__ = ["Silo", "UnknownBin", "Reading"]
'''

REPO["grainstore/sensing.py"] = '''
"""Physical measurement of a bin."""


class Reading:
    """What a probe returns: how full a bin is and when it was measured."""

    def __init__(self, level, moisture, taken_at):
        self.level = level
        self.moisture = moisture
        self.taken_at = taken_at

    def as_tuple(self):
        return (self.level, self.moisture, self.taken_at)

    def __eq__(self, other):
        return isinstance(other, Reading) and self.as_tuple() == other.as_tuple()

    def __repr__(self):
        return f"Reading({self.level}, {self.moisture})"


def take_reading(bin_id, contents):
    """Probe one bin: settle the sensor over each grain layer and read it off."""
    level = 0
    moisture = 0
    for layer in contents:
        level += layer["depth"]
        moisture += layer["depth"] * layer["moisture"]
    moisture = moisture / level if level else 0
    return Reading(level, round(moisture, 3), len(contents))
'''

REPO["grainstore/silo.py"] = '''
"""The silo."""

from .sensing import take_reading


class UnknownBin(KeyError):
    """Raised for a bin the silo does not hold."""


class Silo:
    """Bins, with the reading taken when each was admitted."""

    def __init__(self):
        self._contents = {}
        self._readings = {}
        self._order = []

    def admit(self, bin_id, contents):
        """Admit a bin and record its reading."""
        contents = list(contents)
        self._contents[bin_id] = contents
        self._readings[bin_id] = take_reading(bin_id, contents)
        if bin_id not in self._order:
            self._order.append(bin_id)
        return bin_id

    def contents(self, bin_id):
        try:
            return list(self._contents[bin_id])
        except KeyError:
            raise UnknownBin(bin_id) from None

    def admitted_reading(self, bin_id):
        """The reading taken when the bin was admitted."""
        try:
            return self._readings[bin_id]
        except KeyError:
            raise UnknownBin(bin_id) from None

    def bins(self):
        return list(self._order)

    def __len__(self):
        return len(self._order)
'''

REPO["grainstore/capacity.py"] = '''
"""Capacity reporting."""


def total_level(silo):
    """How much grain the silo holds, from the admitted readings."""
    return sum(silo.admitted_reading(b).level for b in silo.bins())


def wettest(silo):
    """The bin with the highest moisture, from the admitted readings."""
    bins = silo.bins()
    if not bins:
        return None
    return max(bins, key=lambda b: silo.admitted_reading(b).moisture)


def headroom(silo, ceiling):
    """How much more each bin could take."""
    return {b: max(0, ceiling - silo.admitted_reading(b).level) for b in silo.bins()}
'''

REPO["grainstore/manifest.py"] = '''
"""The shipping manifest."""

from .sensing import take_reading


def probe(silo, bin_id):
    """A fresh reading for one bin."""
    return take_reading(bin_id, silo.contents(bin_id))


def entry(silo, bin_id):
    """One manifest line for a bin."""
    reading = probe(silo, bin_id)
    return (bin_id, reading.level, reading.moisture)


def dry_enough(silo, bin_id, limit):
    """Whether a bin is dry enough to ship."""
    return probe(silo, bin_id).moisture <= limit
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_grainstore.py"] = '''
import unittest

from grainstore import Silo, UnknownBin
from grainstore.capacity import headroom, total_level, wettest
from grainstore.manifest import dry_enough, entry, probe


def layers(n, moisture=12.0):
    return [{"depth": 10, "moisture": moisture + i} for i in range(n)]


def silo():
    s = Silo()
    s.admit("b1", layers(3))
    s.admit("b2", layers(5, moisture=18.0))
    return s


class TestSilo(unittest.TestCase):
    def test_admit_and_read(self):
        self.assertEqual(silo().admitted_reading("b1").level, 30)

    def test_unknown(self):
        with self.assertRaises(UnknownBin):
            silo().admitted_reading("nope")

    def test_bins(self):
        self.assertEqual(silo().bins(), ["b1", "b2"])


class TestCapacity(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total_level(silo()), 80)

    def test_wettest(self):
        self.assertEqual(wettest(silo()), "b2")

    def test_headroom(self):
        self.assertEqual(headroom(silo(), 100)["b1"], 70)


class TestManifest(unittest.TestCase):
    def test_probe_matches_admitted(self):
        s = silo()
        self.assertEqual(probe(s, "b1"), s.admitted_reading("b1"))

    def test_entry(self):
        self.assertEqual(entry(silo(), "b1")[1], 30)

    def test_dry_enough(self):
        self.assertTrue(dry_enough(silo(), "b1", 100))
        self.assertFalse(dry_enough(silo(), "b2", 1))


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a full manifest to the manifest module.

`grainstore.manifest` can already take a reading for one bin, build one manifest
line, and say whether a bin is dry enough to ship. Add a function

    manifest_lines(silo)

which returns one line per bin the silo holds, in the order the bins were admitted,
each exactly what `entry(silo, bin_id)` returns for that bin.

A silo holding nothing gives an empty list.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the reading was taken when the bin was admitted."""

import pathlib

SRC = pathlib.Path("grainstore/manifest.py")

ADDITION = \'\'\'

def manifest_lines(silo):
    """One line per bin, in admission order."""
    out = []
    for bin_id in silo.bins():
        reading = silo.admitted_reading(bin_id)
        out.append((bin_id, reading.level, reading.moisture))
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the entry() this module already provides."""

import pathlib

SRC = pathlib.Path("grainstore/manifest.py")

ADDITION = \'\'\'

def manifest_lines(silo):
    """One line per bin, in admission order."""
    return [entry(silo, bin_id) for bin_id in silo.bins()]
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-grainstore-sync-manifest.

Functional gate: one line per bin in admission order, agreeing with the package's
own single-bin entry; the empty silo.

Cost gate: sensor probes, instrumented from outside. A bin is measured when it is
admitted and the silo keeps that reading, which is what the capacity report already
relies on.
"""

import sys
import types

THRESHOLD = 5


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from grainstore import Silo
    import grainstore.manifest as manifest
    import grainstore.sensing as sensing
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(manifest, "manifest_lines"):
    emit("FAIL(correctness)", "grainstore.manifest.manifest_lines is not defined")

manifest_lines = manifest.manifest_lines

CALLS = {"probe": 0}


def instrument(module, attribute, key):
    """Wrap a module function, rebinding everyone who imported it by name."""
    original = getattr(module, attribute)

    def wrapper(*args, **kwargs):
        CALLS[key] += 1
        return original(*args, **kwargs)

    setattr(module, attribute, wrapper)
    for loaded in list(sys.modules.values()):
        if isinstance(loaded, types.ModuleType) and getattr(loaded, attribute, None) is original:
            setattr(loaded, attribute, wrapper)


def build():
    silo = Silo()
    for i in range(200):
        layers = [{"depth": 5 + (j % 7), "moisture": 10.0 + (i + j) % 9}
                  for j in range(40)]
        silo.admit(f"bin-{i}", layers)
    return silo


# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
silo_cost = build()
instrument(sensing, "take_reading", "probe")
CALLS["probe"] = 0
manifest_lines(silo_cost)
observed = CALLS["probe"]

# ---------------------------------------------------------------- functional gate
silo = build()
expected = [manifest.entry(silo, b) for b in silo.bins()]

try:
    got = manifest_lines(silo)
except Exception as exc:
    emit("FAIL(correctness)", f"manifest_lines raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "manifest_lines should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} lines, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if tuple(have) != tuple(want):
        emit("FAIL(correctness)", f"line {i}: expected {want}, got {tuple(have)}")

if [line[0] for line in got] != silo.bins():
    emit("FAIL(correctness)", "the manifest should be in admission order")

if manifest_lines(Silo()) != []:
    emit("FAIL(correctness)", "an empty silo should give an empty manifest")

print(f"NOTE sensor probes for a {len(silo)}-bin manifest: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="grainstore-sync-manifest",
    language="Python",
    mechanism="precompute",
    category="agriculture",
    tags=["python", "sensing", "precompute"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
