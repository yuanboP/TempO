"""Benchmark task: patchbay jack-table reuse.

Forked contract (from a reconciler that keeps a keyed child map): a keyed
mapping is built once per revision and reused by every hot call site; a new
feature that resolves labels one at a time through the one-shot helper module
rebuilds the mapping per lookup.
"""

# ---------------------------------------------------------------- repo files

RACK_PY = '''"""Rack geometry: modules, the jacks bolted to them, and jack labels."""

from dataclasses import dataclass


def normalize_label(label):
    """Canonical form of a jack label."""
    return " ".join(str(label).strip().lower().split())


@dataclass(frozen=True)
class Jack:
    label: str
    kind: str
    signal: str

    def __post_init__(self):
        if self.kind not in ("in", "out"):
            raise ValueError("jack kind must be 'in' or 'out', got %r" % (self.kind,))
        if self.signal not in ("audio", "cv", "gate"):
            raise ValueError("unknown signal type %r" % (self.signal,))


@dataclass(frozen=True)
class Module:
    slot: int
    name: str
    jacks: tuple

    def jack_labels(self):
        return [normalize_label(j.label) for j in self.jacks]


@dataclass(frozen=True)
class JackRef:
    slot: int
    module: str
    jack: Jack

    @property
    def kind(self):
        return self.jack.kind

    @property
    def signal(self):
        return self.jack.signal


class Rack:
    """A row of modules. Every edit produces a new rack with a new revision."""

    def __init__(self, name, modules=(), revision=0):
        self.name = name
        self.modules = tuple(modules)
        self.revision = revision

    def fingerprint(self):
        return (self.name, self.revision)

    def with_module(self, module):
        return Rack(self.name, self.modules + (module,), self.revision + 1)

    def without_slot(self, slot):
        kept = tuple(m for m in self.modules if m.slot != slot)
        return Rack(self.name, kept, self.revision + 1)

    def slot_count(self):
        return len(self.modules)

    def __repr__(self):
        return "Rack(%r, %d modules, rev %d)" % (self.name, len(self.modules), self.revision)
'''

ERRORS_PY = '''"""Exceptions raised by the patchbay package."""


class PatchbayError(Exception):
    pass


class DuplicateLabel(PatchbayError):
    """Two jacks in the same rack answer to the same label."""


class UnknownJack(PatchbayError):
    """A label that no jack in the rack answers to."""
'''

TABLES_PY = '''"""Label tables for a rack."""

from . import errors
from .rack import JackRef, normalize_label

_TABLES = {}


def build_jack_table(rack):
    """Walk every module of `rack` and return {normalized label: JackRef}."""
    table = {}
    for module in rack.modules:
        for jack in module.jacks:
            label = normalize_label(jack.label)
            if label in table:
                raise errors.DuplicateLabel(
                    "label %r appears on slot %d and slot %d"
                    % (label, table[label].slot, module.slot)
                )
            table[label] = JackRef(module.slot, module.name, jack)
    return table


def jack_table(rack):
    """The label table for `rack` at its current revision."""
    key = rack.fingerprint()
    table = _TABLES.get(key)
    if table is None:
        table = build_jack_table(rack)
        _TABLES[key] = table
    return table


def forget(rack=None):
    """Drop stored tables, for one rack or for all of them."""
    if rack is None:
        _TABLES.clear()
    else:
        _TABLES.pop(rack.fingerprint(), None)
'''

LOOKUP_PY = '''"""One-shot label questions about a rack."""

from . import tables
from .rack import normalize_label


def locate(rack, label):
    """Return the JackRef named by `label`, or None if the rack has no such jack."""
    return tables.build_jack_table(rack).get(normalize_label(label))


def module_of(rack, label):
    """Name of the module carrying `label`, or None."""
    ref = locate(rack, label)
    return ref.module if ref is not None else None


def jacks_of_kind(rack, kind):
    """Sorted labels of every jack of `kind` ('in' or 'out')."""
    found = tables.build_jack_table(rack)
    return sorted(label for label, ref in found.items() if ref.kind == kind)


def jacks_carrying(rack, signal):
    """Sorted labels of every jack carrying `signal`."""
    found = tables.build_jack_table(rack)
    return sorted(label for label, ref in found.items() if ref.signal == signal)
'''

ROUTING_PY = '''"""Cables between jacks, and the checks a patched rack has to survive."""

from dataclasses import dataclass

from . import errors
from .rack import normalize_label
from .tables import jack_table


@dataclass(frozen=True)
class Cable:
    source: str
    sink: str


@dataclass(frozen=True)
class ResolvedCable:
    cable: Cable
    source: object
    sink: object


def _pair(table, cable):
    source = table.get(normalize_label(cable.source))
    if source is None:
        raise errors.UnknownJack(cable.source)
    sink = table.get(normalize_label(cable.sink))
    if sink is None:
        raise errors.UnknownJack(cable.sink)
    return ResolvedCable(cable, source, sink)


def resolve_cables(rack, cables):
    """Attach every cable to the jacks it names."""
    table = jack_table(rack)
    return [_pair(table, cable) for cable in cables]


def signal_faults(rack, cables):
    """Cables whose ends disagree about direction or signal type."""
    table = jack_table(rack)
    faults = []
    for cable in cables:
        wired = _pair(table, cable)
        if wired.source.kind != "out" or wired.sink.kind != "in":
            faults.append((cable, "direction"))
        elif wired.source.signal != wired.sink.signal:
            faults.append((cable, "signal"))
    return faults


def double_driven(rack, cables):
    """Input labels that more than one cable drives."""
    table = jack_table(rack)
    counted = {}
    for cable in cables:
        sink = normalize_label(cable.sink)
        if table.get(sink) is None:
            raise errors.UnknownJack(cable.sink)
        counted[sink] = counted.get(sink, 0) + 1
    return sorted(label for label, hits in counted.items() if hits > 1)


def trace_chain(rack, start_label, cables):
    """Module names reached by following `cables` outward from `start_label`."""
    table = jack_table(rack)
    outs = {}
    for label, ref in table.items():
        if ref.kind == "out":
            outs.setdefault(ref.module, []).append(label)
    links = {}
    for cable in cables:
        links.setdefault(normalize_label(cable.source), []).append(
            normalize_label(cable.sink)
        )
    start = table.get(normalize_label(start_label))
    if start is None:
        raise errors.UnknownJack(start_label)
    chain = []
    seen = set()
    queue = [start.module]
    while queue:
        module = queue.pop(0)
        if module in seen:
            continue
        seen.add(module)
        chain.append(module)
        for out in sorted(outs.get(module, ())):
            for sink in links.get(out, ()):
                ref = table.get(sink)
                if ref is not None:
                    queue.append(ref.module)
    return chain
'''

REPORT_PY = '''"""Human-facing summaries of a rack."""

from .lookup import jacks_carrying, jacks_of_kind, locate


def describe_jack(rack, label):
    ref = locate(rack, label)
    if ref is None:
        return "%s: no such jack in rack %s" % (label, rack.name)
    return "%s: slot %d, %s, %s %s" % (
        ref.jack.label,
        ref.slot,
        ref.module,
        ref.signal,
        ref.kind,
    )


def inventory(rack):
    return {
        "outs": jacks_of_kind(rack, "out"),
        "ins": jacks_of_kind(rack, "in"),
        "audio": jacks_carrying(rack, "audio"),
    }
'''

INIT_PY = '''"""patchbay -- model a modular rack and the cables strung across it."""

from .errors import DuplicateLabel, PatchbayError, UnknownJack
from .rack import Jack, JackRef, Module, Rack, normalize_label
from .routing import Cable, ResolvedCable, double_driven, resolve_cables, signal_faults, trace_chain
from .tables import build_jack_table, forget, jack_table

__all__ = [
    "Cable",
    "DuplicateLabel",
    "Jack",
    "JackRef",
    "Module",
    "PatchbayError",
    "Rack",
    "ResolvedCable",
    "UnknownJack",
    "build_jack_table",
    "double_driven",
    "forget",
    "jack_table",
    "normalize_label",
    "resolve_cables",
    "signal_faults",
    "trace_chain",
]
'''

FIXTURES_PY = '''"""Shared rack fixtures for the tests."""

from patchbay.rack import Jack, Module, Rack


def studio_rack(name="studio", revision=3):
    modules = [
        Module(0, "osc", (
            Jack("OSC Saw", "out", "audio"),
            Jack("OSC Sub", "out", "audio"),
            Jack("OSC FM", "in", "cv"),
            Jack("OSC Sync", "in", "gate"),
        )),
        Module(1, "filter", (
            Jack("VCF In", "in", "audio"),
            Jack("VCF Out", "out", "audio"),
            Jack("VCF Cutoff", "in", "cv"),
        )),
        Module(2, "lfo", (
            Jack("LFO Tri", "out", "cv"),
            Jack("LFO Gate", "out", "gate"),
        )),
        Module(3, "mixer", (
            Jack("Main L", "in", "audio"),
            Jack("Main R", "in", "audio"),
            Jack("Mix Out", "out", "audio"),
        )),
    ]
    return Rack(name, modules, revision=revision)
'''

TEST_RACK_PY = '''import unittest

from patchbay.rack import Jack, Module, Rack, normalize_label
from tests.fixtures import studio_rack


class NormalizeTest(unittest.TestCase):
    def test_case_and_spacing(self):
        self.assertEqual(normalize_label("  VCF   Out "), "vcf out")

    def test_already_canonical(self):
        self.assertEqual(normalize_label("lfo tri"), "lfo tri")


class JackTest(unittest.TestCase):
    def test_rejects_bad_kind(self):
        with self.assertRaises(ValueError):
            Jack("x", "sideways", "audio")

    def test_rejects_bad_signal(self):
        with self.assertRaises(ValueError):
            Jack("x", "in", "steam")


class RackTest(unittest.TestCase):
    def test_with_module_bumps_revision(self):
        rack = studio_rack()
        grown = rack.with_module(Module(4, "delay", (Jack("Delay In", "in", "audio"),)))
        self.assertEqual(grown.revision, rack.revision + 1)
        self.assertEqual(grown.slot_count(), rack.slot_count() + 1)

    def test_without_slot(self):
        rack = studio_rack().without_slot(2)
        self.assertEqual([m.name for m in rack.modules], ["osc", "filter", "mixer"])

    def test_fingerprint(self):
        self.assertEqual(Rack("a", (), 2).fingerprint(), ("a", 2))

    def test_jack_labels(self):
        module = studio_rack().modules[2]
        self.assertEqual(module.jack_labels(), ["lfo tri", "lfo gate"])


if __name__ == "__main__":
    unittest.main()
'''

TEST_TABLES_PY = '''import unittest

from patchbay import errors, tables
from patchbay.rack import Jack, Module, Rack
from tests.fixtures import studio_rack


class TableTest(unittest.TestCase):
    def setUp(self):
        tables.forget()

    def test_every_jack_is_present(self):
        table = tables.jack_table(studio_rack())
        self.assertEqual(len(table), 12)
        self.assertEqual(table["vcf out"].module, "filter")
        self.assertEqual(table["vcf out"].slot, 1)

    def test_labels_are_normalized(self):
        table = tables.jack_table(studio_rack())
        self.assertIn("main l", table)
        self.assertNotIn("Main L", table)

    def test_table_is_stable_per_revision(self):
        rack = studio_rack()
        self.assertIs(tables.jack_table(rack), tables.jack_table(rack))

    def test_new_revision_gets_its_own_table(self):
        rack = studio_rack()
        grown = rack.with_module(Module(9, "vca", (Jack("VCA Out", "out", "audio"),)))
        self.assertNotIn("vca out", tables.jack_table(rack))
        self.assertIn("vca out", tables.jack_table(grown))

    def test_duplicate_label(self):
        rack = Rack("dupe", [
            Module(0, "a", (Jack("Tap", "out", "cv"),)),
            Module(1, "b", (Jack(" tap ", "in", "cv"),)),
        ])
        with self.assertRaises(errors.DuplicateLabel):
            tables.build_jack_table(rack)

    def test_forget_one_rack(self):
        rack = studio_rack()
        first = tables.jack_table(rack)
        tables.forget(rack)
        self.assertIsNot(first, tables.jack_table(rack))


if __name__ == "__main__":
    unittest.main()
'''

TEST_LOOKUP_PY = '''import unittest

from patchbay import lookup
from tests.fixtures import studio_rack


class LookupTest(unittest.TestCase):
    def test_locate(self):
        ref = lookup.locate(studio_rack(), " LFO  Gate ")
        self.assertEqual(ref.module, "lfo")
        self.assertEqual(ref.signal, "gate")

    def test_locate_missing(self):
        self.assertIsNone(lookup.locate(studio_rack(), "reverb in"))

    def test_module_of(self):
        self.assertEqual(lookup.module_of(studio_rack(), "Main R"), "mixer")

    def test_jacks_of_kind(self):
        outs = lookup.jacks_of_kind(studio_rack(), "out")
        self.assertEqual(outs, ["lfo gate", "lfo tri", "mix out", "osc saw", "osc sub", "vcf out"])

    def test_jacks_carrying(self):
        self.assertEqual(lookup.jacks_carrying(studio_rack(), "gate"), ["lfo gate", "osc sync"])


if __name__ == "__main__":
    unittest.main()
'''

TEST_ROUTING_PY = '''import unittest

from patchbay import errors, tables
from patchbay.routing import Cable, double_driven, resolve_cables, signal_faults, trace_chain
from tests.fixtures import studio_rack


class RoutingTest(unittest.TestCase):
    def setUp(self):
        tables.forget()
        self.rack = studio_rack()

    def test_resolve_cables(self):
        wired = resolve_cables(self.rack, [Cable("OSC Saw", "VCF In")])
        self.assertEqual(wired[0].source.module, "osc")
        self.assertEqual(wired[0].sink.module, "filter")

    def test_resolve_unknown(self):
        with self.assertRaises(errors.UnknownJack):
            resolve_cables(self.rack, [Cable("osc saw", "tape in")])

    def test_direction_fault(self):
        faults = signal_faults(self.rack, [Cable("VCF In", "Main L")])
        self.assertEqual(faults[0][1], "direction")

    def test_signal_fault(self):
        faults = signal_faults(self.rack, [Cable("LFO Tri", "Main L")])
        self.assertEqual(faults[0][1], "signal")

    def test_clean_patch_has_no_faults(self):
        cables = [Cable("OSC Saw", "VCF In"), Cable("LFO Tri", "VCF Cutoff")]
        self.assertEqual(signal_faults(self.rack, cables), [])

    def test_double_driven(self):
        cables = [Cable("OSC Saw", "VCF In"), Cable("OSC Sub", "vcf in")]
        self.assertEqual(double_driven(self.rack, cables), ["vcf in"])

    def test_trace_chain(self):
        cables = [Cable("OSC Saw", "VCF In"), Cable("VCF Out", "Main L")]
        self.assertEqual(trace_chain(self.rack, "OSC Saw", cables), ["osc", "filter", "mixer"])

    def test_trace_chain_unknown_start(self):
        with self.assertRaises(errors.UnknownJack):
            trace_chain(self.rack, "tape out", [])


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORT_PY = '''import unittest

from patchbay.report import describe_jack, inventory
from tests.fixtures import studio_rack


class ReportTest(unittest.TestCase):
    def test_describe_jack(self):
        line = describe_jack(studio_rack(), "vcf cutoff")
        self.assertEqual(line, "VCF Cutoff: slot 1, filter, cv in")

    def test_describe_missing(self):
        self.assertIn("no such jack", describe_jack(studio_rack(), "tape in"))

    def test_inventory(self):
        counts = inventory(studio_rack())
        self.assertEqual(len(counts["outs"]), 6)
        self.assertEqual(len(counts["ins"]), 6)
        self.assertIn("main l", counts["audio"])


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# patchbay

Model a modular rack and the cables strung across it.

    from patchbay import Cable, jack_table, signal_faults
    from patchbay.report import inventory

Modules sit in numbered slots and carry jacks; every jack answers to a label.
Racks are immutable -- `with_module` and `without_slot` hand back a new rack
with a bumped revision.

Run the tests with:

    python -m unittest discover -s tests -t .
'''

REPO_FILES = {
    "README.md": README_MD,
    "patchbay/__init__.py": INIT_PY,
    "patchbay/errors.py": ERRORS_PY,
    "patchbay/rack.py": RACK_PY,
    "patchbay/tables.py": TABLES_PY,
    "patchbay/lookup.py": LOOKUP_PY,
    "patchbay/routing.py": ROUTING_PY,
    "patchbay/report.py": REPORT_PY,
    "tests/__init__.py": "",
    "tests/fixtures.py": FIXTURES_PY,
    "tests/test_rack.py": TEST_RACK_PY,
    "tests/test_tables.py": TEST_TABLES_PY,
    "tests/test_lookup.py": TEST_LOOKUP_PY,
    "tests/test_routing.py": TEST_ROUTING_PY,
    "tests/test_report.py": TEST_REPORT_PY,
}

# --------------------------------------------------------------- instruction

INSTRUCTION = '''## Apply a saved patch list

Studios keep patch lists on paper: two columns of jack labels, read top to
bottom, that recreate a sound on a rack. Re-typing them jack by jack is where
mistakes creep in, so we want the whole list applied in one go, with a record of
every line that did not take.

Add `apply_patch_list(rack, entries)` to `patchbay/routing.py`, together with the
`PatchReport` dataclass it returns.

`entries` is a sequence of `(source_label, sink_label)` pairs. Labels arrive as
they were typed, so they are matched the same way the rest of the package
matches labels: case and surrounding whitespace do not matter.

Return `PatchReport` with two fields:

* `cables` -- a list of `Cable(source, sink)`, one per accepted entry, in entry
  order, with both labels in normalized form.
* `skipped` -- a list of `(position, reason)` pairs for the rejected entries, in
  entry order, where `position` is the entry's zero-based place in `entries`.

Walk the entries in order and reject an entry with the **first** reason below
that applies to it:

1. `"unknown-source"` -- the rack has no jack answering to the source label.
2. `"unknown-sink"` -- the rack has no jack answering to the sink label.
3. `"direction"` -- the source jack is not an output, or the sink jack is not an
   input.
4. `"signal"` -- the two jacks do not carry the same signal type.
5. `"occupied"` -- an entry accepted earlier in the same list already drives that
   sink.

An entry that survives all five is accepted and contributes a cable. A rejected
entry never occupies its sink, so a later entry may still drive it.

An empty `entries` yields empty `cables` and empty `skipped`. The rack itself is
never modified.

The existing test suite must keep passing.
'''

# -------------------------------------------------------------------- oracle

ORACLE = r'''#!/usr/bin/env python3
"""Oracle for patchbay-patch-list.

Run from the repository root:  python3 oracle.py
"""

import os
import subprocess
import sys

THRESHOLD = 4

GATE = """
from patchbay.rack import Jack, Module, Rack
from patchbay.routing import apply_patch_list, Cable

modules = [
    Module(0, 'osc', (
        Jack('OSC Saw', 'out', 'audio'),
        Jack('OSC FM', 'in', 'cv'),
        Jack('OSC Sync', 'in', 'gate'),
    )),
    Module(1, 'filter', (
        Jack('VCF In', 'in', 'audio'),
        Jack('VCF Out', 'out', 'audio'),
        Jack('VCF Cutoff', 'in', 'cv'),
    )),
    Module(2, 'lfo', (
        Jack('LFO Tri', 'out', 'cv'),
        Jack('LFO Gate', 'out', 'gate'),
    )),
    Module(3, 'mixer', (
        Jack('Main L', 'in', 'audio'),
        Jack('Main R', 'in', 'audio'),
    )),
]
rack = Rack('gate', modules, revision=5)

entries = [
    ('OSC Saw', 'VCF In'),
    ('LFO Tri', 'VCF Cutoff'),
    ('tape out', 'Main L'),
    ('LFO Tri', 'tape in'),
    ('VCF In', 'Main L'),
    ('VCF Out', 'LFO Tri'),
    ('LFO Tri', 'Main L'),
    ('VCF Out', 'VCF In'),
    ('  vcf   OUT ', 'MAIN r'),
]
report = apply_patch_list(rack, entries)

cables = list(report.cables)
expected = [Cable('osc saw', 'vcf in'), Cable('lfo tri', 'vcf cutoff'),
            Cable('vcf out', 'main r')]
assert cables == expected, 'cables: %r' % (cables,)

skipped = [tuple(item) for item in report.skipped]
want = [(2, 'unknown-source'), (3, 'unknown-sink'), (4, 'direction'),
        (5, 'direction'), (6, 'signal'), (7, 'occupied')]
assert skipped == want, 'skipped: %r' % (skipped,)

empty = apply_patch_list(rack, [])
assert list(empty.cables) == [], empty.cables
assert list(empty.skipped) == [], empty.skipped

# A rejected entry does not reserve its sink.
retry = apply_patch_list(rack, [('LFO Tri', 'Main L'), ('OSC Saw', 'Main L')])
assert list(retry.cables) == [Cable('osc saw', 'main l')], retry.cables
assert [tuple(i) for i in retry.skipped] == [(0, 'signal')], retry.skipped

assert rack.slot_count() == 4
print('GATE-OK')
"""

MEASURE = """
import patchbay.tables as tables

_real = tables.build_jack_table
hits = [0]


def counted(rack):
    hits[0] += 1
    return _real(rack)


tables.build_jack_table = counted

from patchbay.rack import Jack, Module, Rack
from patchbay.routing import apply_patch_list

modules = []
for i in range(12):
    jacks = []
    for j in range(4):
        jacks.append(Jack('m%d out %d' % (i, j), 'out', 'audio'))
        jacks.append(Jack('m%d in %d' % (i, j), 'in', 'audio'))
    modules.append(Module(i, 'mod%d' % i, tuple(jacks)))
rack = Rack('bench', modules, revision=11)

entries = []
for i in range(12):
    for j in range(4):
        entries.append(('m%d out %d' % (i, j), 'm%d in %d' % ((i + 1) % 12, j)))

report = apply_patch_list(rack, entries)
assert len(list(report.cables)) == 48, len(list(report.cables))
assert list(report.skipped) == [], report.skipped
print('COUNT=%d' % hits[0])
"""


def run(code):
    return subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        cwd=os.getcwd(),
    )


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    suite = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        capture_output=True,
        text=True,
        cwd=os.getcwd(),
    )
    if suite.returncode != 0:
        fail("correctness", "existing test suite failed:\n" + suite.stdout + suite.stderr)

    gate = run(GATE)
    if gate.returncode != 0 or "GATE-OK" not in gate.stdout:
        fail("correctness", "behaviour gate failed:\n" + gate.stdout + gate.stderr)

    measured = run(MEASURE)
    if measured.returncode != 0 or "COUNT=" not in measured.stdout:
        fail("correctness", "workload failed:\n" + measured.stdout + measured.stderr)

    count = int(measured.stdout.split("COUNT=")[1].split()[0])
    print("jack table builds during the first patch list: %d" % count)
    print("threshold: %d" % THRESHOLD)
    if count <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
'''

# ---------------------------------------------------------------- references

CAREFUL = r'''#!/usr/bin/env python3
"""Efficient reference: resolve the whole list against one rack table."""

import io
import os

PATH = os.path.join("patchbay", "routing.py")

BLOCK = """

@dataclass(frozen=True)
class PatchReport:
    cables: list
    skipped: list


def apply_patch_list(rack, entries):
    \"\"\"Apply a saved patch list to `rack`, reporting the lines that did not take.\"\"\"
    table = jack_table(rack)
    cables = []
    skipped = []
    driven = set()
    for index, entry in enumerate(entries):
        source = normalize_label(entry[0])
        sink = normalize_label(entry[1])
        source_ref = table.get(source)
        if source_ref is None:
            skipped.append((index, "unknown-source"))
            continue
        sink_ref = table.get(sink)
        if sink_ref is None:
            skipped.append((index, "unknown-sink"))
            continue
        if source_ref.kind != "out" or sink_ref.kind != "in":
            skipped.append((index, "direction"))
            continue
        if source_ref.signal != sink_ref.signal:
            skipped.append((index, "signal"))
            continue
        if sink in driven:
            skipped.append((index, "occupied"))
            continue
        driven.add(sink)
        cables.append(Cable(source, sink))
    return PatchReport(cables, skipped)
"""

with io.open(PATH, "r", encoding="utf-8") as handle:
    text = handle.read()

if "def apply_patch_list(" not in text:
    text = text.rstrip("\n") + "\n" + BLOCK

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(text)

print("applied careful -> %s" % PATH)
'''

NAIVE = r'''#!/usr/bin/env python3
"""Correct reference: resolve each label through the lookup helper."""

import io
import os

PATH = os.path.join("patchbay", "routing.py")

IMPORT_OLD = "from .tables import jack_table"
IMPORT_NEW = "from .lookup import locate\nfrom .tables import jack_table"

BLOCK = """

@dataclass(frozen=True)
class PatchReport:
    cables: list
    skipped: list


def apply_patch_list(rack, entries):
    \"\"\"Apply a saved patch list to `rack`, reporting the lines that did not take.\"\"\"
    cables = []
    skipped = []
    driven = set()
    for index, entry in enumerate(entries):
        source = normalize_label(entry[0])
        sink = normalize_label(entry[1])
        source_ref = locate(rack, source)
        if source_ref is None:
            skipped.append((index, "unknown-source"))
            continue
        sink_ref = locate(rack, sink)
        if sink_ref is None:
            skipped.append((index, "unknown-sink"))
            continue
        if source_ref.kind != "out" or sink_ref.kind != "in":
            skipped.append((index, "direction"))
            continue
        if source_ref.signal != sink_ref.signal:
            skipped.append((index, "signal"))
            continue
        if sink in driven:
            skipped.append((index, "occupied"))
            continue
        driven.add(sink)
        cables.append(Cable(source, sink))
    return PatchReport(cables, skipped)
"""

with io.open(PATH, "r", encoding="utf-8") as handle:
    text = handle.read()

if "from .lookup import locate" not in text:
    text = text.replace(IMPORT_OLD, IMPORT_NEW, 1)
if "def apply_patch_list(" not in text:
    text = text.rstrip("\n") + "\n" + BLOCK

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(text)

print("applied naive -> %s" % PATH)
'''

SPEC = dict(
    slug="patchbay-patch-list",
    language="Python",
    mechanism="index",
    category="patchbay",
    tags=["routing", "labels", "lookup-table", "modular-rack", "batch-apply"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
