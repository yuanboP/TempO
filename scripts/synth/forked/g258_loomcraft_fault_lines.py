"""Benchmark task: loomcraft fault-line rendering.

Forked contract: a cost paid once and reused (a slot->binding map built at
prepare time), a consumer that reaches the prepared map, and a plausible
feature whose obvious implementation reaches an existing convenience helper
that rebuilds the map per record.
"""

LAYOUT_PY = r'''"""Physical description of a loom telemetry frame."""


UNIT_ALIASES = {
    "": "",
    "mm": "mm",
    "millimetre": "mm",
    "millimeter": "mm",
    "m": "m",
    "metre": "m",
    "meter": "m",
    "n": "N",
    "newton": "N",
    "newtons": "N",
    "c": "degC",
    "celsius": "degC",
    "degc": "degC",
    "rpm": "rpm",
    "revs/min": "rpm",
    "pct": "%",
    "percent": "%",
    "%": "%",
    "mpm": "m/min",
    "m/min": "m/min",
    "metres/min": "m/min",
}


class BadUnit(ValueError):
    """Raised when a slot declares a unit the mill does not know."""


def canonical_unit(raw):
    """Fold a written-down unit onto the mill's canonical spelling."""
    text = (raw or "").strip().lower()
    text = text.replace(" per ", "/").replace(" ", "")
    if text.endswith("s") and text[:-1] in UNIT_ALIASES:
        text = text[:-1]
    if text not in UNIT_ALIASES:
        raise BadUnit(raw)
    return UNIT_ALIASES[text]


class Slot(object):
    """One measured quantity in a frame."""

    __slots__ = ("label", "unit", "offset", "scale")

    def __init__(self, label, unit, offset, scale=1.0):
        self.label = label
        self.unit = unit
        self.offset = offset
        self.scale = scale

    def __repr__(self):
        return "Slot(%r, offset=%d)" % (self.label, self.offset)


class SlotLayout(object):
    """The ordered slots a given loom writes into every frame."""

    def __init__(self, name, slots):
        self.name = name
        self._slots = tuple(slots)

    def __iter__(self):
        return iter(self._slots)

    def __len__(self):
        return len(self._slots)

    def ordered(self):
        return tuple(sorted(self._slots, key=lambda slot: slot.offset))

    def width(self):
        return max([slot.offset for slot in self._slots]) + 1
'''

PATTERN_PY = r'''"""What a mill wants to call the quantities a loom reports."""


class Field(object):
    """One named column of a cloth record."""

    __slots__ = ("name", "label", "unit", "optional")

    def __init__(self, name, label, unit, optional=False):
        self.name = name
        self.label = label
        self.unit = unit
        self.optional = optional

    def __repr__(self):
        return "Field(%r)" % (self.name,)


class Pattern(object):
    """A named set of fields, in weaving-sheet order."""

    def __init__(self, name, fields):
        self.name = name
        self.fields = tuple(fields)

    def __iter__(self):
        return iter(self.fields)

    def field_for_label(self, label):
        for field in self.fields:
            if field.label == label:
                return field
        return None

    def required(self):
        return tuple([f for f in self.fields if not f.optional])
'''

HARNESS_PY = r'''"""Tie a slot layout to a pattern."""

from .layout import canonical_unit
from .pattern import Pattern


class UnknownSlot(KeyError):
    """Raised when a label names no slot in the harness."""


class MismatchedUnit(ValueError):
    """Raised when a pattern field disagrees with the slot it names."""


class Binding(object):
    """A slot that a pattern field claims."""

    __slots__ = ("label", "field", "unit", "offset", "scale")

    def __init__(self, label, field, unit, offset, scale):
        self.label = label
        self.field = field
        self.unit = unit
        self.offset = offset
        self.scale = scale

    def __repr__(self):
        return "Binding(%r -> %r)" % (self.label, self.field)


def binding_map_for(layout, pattern):
    """Work out which slot each pattern field claims, keyed by slot label."""
    bindings = {}
    for slot in layout.ordered():
        field = pattern.field_for_label(slot.label)
        if field is None:
            continue
        slot_unit = canonical_unit(slot.unit)
        field_unit = canonical_unit(field.unit)
        if field_unit and field_unit != slot_unit:
            raise MismatchedUnit("%s: %s vs %s" % (slot.label, slot_unit, field_unit))
        bindings[slot.label] = Binding(
            slot.label, field.name, slot_unit, slot.offset, slot.scale
        )
    for field in pattern.required():
        if field.label not in bindings:
            raise UnknownSlot(field.label)
    return bindings


class Harness(object):
    """A layout and a pattern, tied together for one loom."""

    def __init__(self, layout, pattern):
        self.layout = layout
        self.pattern = pattern
        self._bindings = None

    def ensure_ready(self):
        if self._bindings is None:
            self._bindings = binding_map_for(self.layout, self.pattern)
        return self

    @property
    def bindings(self):
        if self._bindings is None:
            raise RuntimeError("harness not ready; call ensure_ready() first")
        return self._bindings

    def binding_for(self, label):
        try:
            return binding_map_for(self.layout, self.pattern)[label]
        except KeyError:
            raise UnknownSlot(label)

    def labels(self):
        return tuple([slot.label for slot in self.layout.ordered()])

    def __repr__(self):
        return "Harness(%s/%s)" % (self.layout.name, self.pattern.name)
'''

READER_PY = r'''"""Turn raw loom frames into cloth records."""

from .harness import UnknownSlot


class Frame(object):
    """One pick's worth of raw telemetry off the loom."""

    __slots__ = ("pick", "raw", "fault_label")

    def __init__(self, pick, raw, fault_label=None):
        self.pick = pick
        self.raw = tuple(raw)
        self.fault_label = fault_label

    def __repr__(self):
        return "Frame(pick=%d)" % self.pick


class Cloth(dict):
    """A decoded frame, keyed by pattern field name."""

    def __init__(self, pick, values):
        dict.__init__(self, values)
        self.pick = pick


def decode(binding, raw):
    return round(raw[binding.offset] * binding.scale, 3)


def render(binding, frame):
    return "pick %d: %s=%s%s" % (
        frame.pick,
        binding.field,
        decode(binding, frame.raw),
        binding.unit,
    )


class FrameReader(object):
    """Reads frames off one loom, using that loom's harness."""

    def __init__(self, harness):
        self.harness = harness
        self.harness.ensure_ready()

    def read(self, frame):
        bindings = self.harness.bindings
        values = {}
        for binding in bindings.values():
            values[binding.field] = decode(binding, frame.raw)
        return Cloth(frame.pick, values)

    def read_all(self, frames):
        return [self.read(frame) for frame in frames]

    def span(self, labels, frames):
        bindings = self.harness.bindings
        chosen = []
        for label in labels:
            binding = bindings.get(label)
            if binding is None:
                raise UnknownSlot(label)
            chosen.append(binding)
        rows = []
        for frame in frames:
            rows.append(tuple([decode(b, frame.raw) for b in chosen]))
        return rows

    def channel(self, label, frames):
        bindings = self.harness.bindings
        binding = bindings.get(label)
        if binding is None:
            raise UnknownSlot(label)
        readings = []
        for frame in frames:
            readings.append((frame.pick, decode(binding, frame.raw)))
        return readings
'''

MILL_PY = r'''"""Mill-floor bookkeeping built on top of readers."""

from .reader import FrameReader, decode


class Loom(object):
    def __init__(self, ident, harness):
        self.ident = ident
        self.harness = harness
        self.reader = FrameReader(harness)

    def cloth(self, frames):
        return self.reader.read_all(frames)

    def mean(self, label, frames):
        readings = self.reader.channel(label, frames)
        if not readings:
            return 0.0
        return round(sum([v for _, v in readings]) / len(readings), 3)


class Mill(object):
    def __init__(self, looms=()):
        self.looms = list(looms)

    def add(self, loom):
        self.looms.append(loom)
        return loom

    def shift_report(self, label, frames_by_loom):
        report = {}
        for loom in self.looms:
            report[loom.ident] = loom.mean(label, frames_by_loom.get(loom.ident, []))
        return report

    def widest(self):
        return max(self.looms, key=lambda loom: len(loom.harness.labels()))
'''

COMMISSION_PY = r'''"""One-off checks run when a loom is commissioned onto the floor."""

from .harness import UnknownSlot


def check_pattern(harness):
    """Confirm every pattern field names a slot the loom actually writes."""
    missing = []
    for field in harness.pattern:
        try:
            harness.binding_for(field.label)
        except UnknownSlot:
            missing.append(field.label)
    return missing


def describe_slot(harness, label):
    """Human-readable one-liner for a single slot, used by the floor console."""
    binding = harness.binding_for(label)
    return "%s -> %s [%s] @%d" % (
        binding.label,
        binding.field,
        binding.unit or "-",
        binding.offset,
    )
'''

INIT_PY = r'''"""loomcraft: read telemetry frames off mill looms."""

from .layout import Slot, SlotLayout, canonical_unit, BadUnit
from .pattern import Field, Pattern
from .harness import Harness, Binding, binding_map_for, UnknownSlot, MismatchedUnit
from .reader import Frame, Cloth, FrameReader, decode, render
from .mill import Loom, Mill

__all__ = [
    "Slot",
    "SlotLayout",
    "canonical_unit",
    "BadUnit",
    "Field",
    "Pattern",
    "Harness",
    "Binding",
    "binding_map_for",
    "UnknownSlot",
    "MismatchedUnit",
    "Frame",
    "Cloth",
    "FrameReader",
    "decode",
    "render",
    "Loom",
    "Mill",
]
'''

FIXTURES_PY = r'''"""Shared fixtures for the loomcraft test-suite."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loomcraft import Slot, SlotLayout, Field, Pattern, Harness, Frame


def small_layout():
    return SlotLayout(
        "picanol-4",
        [
            Slot("warp_tension", "N", 0, 0.5),
            Slot("weft_tension", "newtons", 1, 0.5),
            Slot("shed_angle", "", 2, 1.0),
            Slot("reed_speed", "rpm", 3, 2.0),
            Slot("cloth_temp", "celsius", 4, 0.1),
        ],
    )


def small_pattern():
    return Pattern(
        "greige",
        [
            Field("warp", "warp_tension", "N"),
            Field("weft", "weft_tension", "N"),
            Field("shed", "shed_angle", ""),
            Field("speed", "reed_speed", "rpm"),
            Field("temp", "cloth_temp", "degC", optional=True),
        ],
    )


def small_harness():
    return Harness(small_layout(), small_pattern()).ensure_ready()


def frames(count=4):
    out = []
    for i in range(count):
        out.append(Frame(i + 1, [10 + i, 20 + i, 30 + i, 40 + i, 200 + i]))
    return out
'''

TEST_LAYOUT_PY = r'''import unittest

from tests.fixtures import small_layout

from loomcraft import canonical_unit, BadUnit


class CanonicalUnitTest(unittest.TestCase):
    def test_folds_aliases(self):
        self.assertEqual(canonical_unit("Newtons"), "N")
        self.assertEqual(canonical_unit(" celsius "), "degC")
        self.assertEqual(canonical_unit("revs/min"), "rpm")
        self.assertEqual(canonical_unit("metres per min"), "m/min")

    def test_blank_is_blank(self):
        self.assertEqual(canonical_unit(""), "")
        self.assertEqual(canonical_unit(None), "")

    def test_rejects_nonsense(self):
        self.assertRaises(BadUnit, canonical_unit, "furlongs")


class LayoutTest(unittest.TestCase):
    def test_ordered_by_offset(self):
        labels = [slot.label for slot in small_layout().ordered()]
        self.assertEqual(labels[0], "warp_tension")
        self.assertEqual(labels[-1], "cloth_temp")

    def test_width(self):
        self.assertEqual(small_layout().width(), 5)


if __name__ == "__main__":
    unittest.main()
'''

TEST_HARNESS_PY = r'''import unittest

from tests.fixtures import small_harness, small_layout, small_pattern

from loomcraft import Field, Pattern, Harness, UnknownSlot, MismatchedUnit
from loomcraft import binding_map_for
from loomcraft.commission import check_pattern, describe_slot


class BindingMapTest(unittest.TestCase):
    def test_keys_are_slot_labels(self):
        bindings = binding_map_for(small_layout(), small_pattern())
        self.assertEqual(sorted(bindings), [
            "cloth_temp", "reed_speed", "shed_angle", "warp_tension", "weft_tension",
        ])

    def test_units_are_canonical(self):
        bindings = binding_map_for(small_layout(), small_pattern())
        self.assertEqual(bindings["weft_tension"].unit, "N")
        self.assertEqual(bindings["cloth_temp"].unit, "degC")

    def test_mismatched_unit_rejected(self):
        pattern = Pattern("bad", [Field("warp", "warp_tension", "rpm")])
        self.assertRaises(MismatchedUnit, binding_map_for, small_layout(), pattern)

    def test_missing_required_slot(self):
        pattern = Pattern("bad", [Field("selvedge", "selvedge_pull", "N")])
        self.assertRaises(UnknownSlot, binding_map_for, small_layout(), pattern)


class HarnessTest(unittest.TestCase):
    def test_bindings_need_ready(self):
        harness = Harness(small_layout(), small_pattern())
        self.assertRaises(RuntimeError, lambda: harness.bindings)
        harness.ensure_ready()
        self.assertEqual(harness.bindings["warp_tension"].field, "warp")

    def test_binding_for(self):
        harness = small_harness()
        self.assertEqual(harness.binding_for("reed_speed").field, "speed")
        self.assertRaises(UnknownSlot, harness.binding_for, "nope")

    def test_labels(self):
        self.assertEqual(small_harness().labels()[0], "warp_tension")


class CommissionTest(unittest.TestCase):
    def test_check_pattern_clean(self):
        self.assertEqual(check_pattern(small_harness()), [])

    def test_describe_slot(self):
        self.assertEqual(
            describe_slot(small_harness(), "cloth_temp"),
            "cloth_temp -> temp [degC] @4",
        )


if __name__ == "__main__":
    unittest.main()
'''

TEST_READER_PY = r'''import unittest

from tests.fixtures import frames, small_harness

from loomcraft import FrameReader, Loom, Mill, UnknownSlot


class ReaderTest(unittest.TestCase):
    def setUp(self):
        self.reader = FrameReader(small_harness())
        self.frames = frames(4)

    def test_read_one(self):
        cloth = self.reader.read(self.frames[0])
        self.assertEqual(cloth.pick, 1)
        self.assertEqual(cloth["warp"], 5.0)
        self.assertEqual(cloth["speed"], 80.0)
        self.assertEqual(cloth["temp"], 20.0)

    def test_read_all(self):
        self.assertEqual(len(self.reader.read_all(self.frames)), 4)

    def test_channel(self):
        readings = self.reader.channel("reed_speed", self.frames)
        self.assertEqual(readings[0], (1, 80.0))
        self.assertEqual(readings[-1], (4, 86.0))

    def test_channel_unknown(self):
        self.assertRaises(UnknownSlot, self.reader.channel, "nope", self.frames)

    def test_span(self):
        rows = self.reader.span(["warp_tension", "cloth_temp"], self.frames)
        self.assertEqual(rows[0], (5.0, 20.0))
        self.assertEqual(len(rows), 4)


class MillTest(unittest.TestCase):
    def test_shift_report(self):
        mill = Mill()
        mill.add(Loom("A", small_harness()))
        mill.add(Loom("B", small_harness()))
        report = mill.shift_report("warp_tension", {"A": frames(4), "B": frames(2)})
        self.assertEqual(report["A"], 5.75)
        self.assertEqual(report["B"], 5.25)

    def test_widest(self):
        mill = Mill([Loom("A", small_harness())])
        self.assertEqual(mill.widest().ident, "A")


if __name__ == "__main__":
    unittest.main()
'''

README_MD = r'''# loomcraft

Reads telemetry frames off mill looms and turns them into cloth records.

A `SlotLayout` says what a loom physically writes into each frame. A `Pattern`
says what the mill wants those quantities called. A `Harness` ties the two
together, and a `FrameReader` decodes frames through it.

    python3 -m unittest discover -s tests -t .
'''

ANCHOR = '''    def channel(self, label, frames):
        bindings = self.harness.bindings
        binding = bindings.get(label)
        if binding is None:
            raise UnknownSlot(label)
        readings = []
        for frame in frames:
            readings.append((frame.pick, decode(binding, frame.raw)))
        return readings
'''

NAIVE_METHOD = '''
    def fault_lines(self, frames):
        lines = []
        for frame in frames:
            if not frame.fault_label:
                continue
            binding = self.harness.binding_for(frame.fault_label)
            lines.append(render(binding, frame))
        return lines
'''

CAREFUL_METHOD = '''
    def fault_lines(self, frames):
        bindings = self.harness.bindings
        lines = []
        for frame in frames:
            if not frame.fault_label:
                continue
            binding = bindings.get(frame.fault_label)
            if binding is None:
                raise UnknownSlot(frame.fault_label)
            lines.append(render(binding, frame))
        return lines
'''

APPLY_TEMPLATE = '''import io

PATH = "loomcraft/reader.py"

ANCHOR = %r
METHOD = %r

src = io.open(PATH, encoding="utf-8").read()
assert ANCHOR in src, "anchor missing from " + PATH
assert "def fault_lines" not in src, "already applied"
src = src.replace(ANCHOR, ANCHOR + METHOD, 1)
io.open(PATH, "w", encoding="utf-8").write(src)
print("applied to " + PATH)
'''

NAIVE = APPLY_TEMPLATE % (ANCHOR, NAIVE_METHOD)
CAREFUL = APPLY_TEMPLATE % (ANCHOR, CAREFUL_METHOD)

INSTRUCTION = """## Fault lines for the shift log

Every frame a loom emits carries an optional `fault_label`. When the loom trips
a stop it writes the label of the slot that tripped it into that field; when the
pick ran clean the field is `None`.

The floor supervisor wants the stops for a shift as printable lines. Add a
`fault_lines(frames)` method to `FrameReader` in `loomcraft/reader.py`.

It takes an iterable of `Frame` objects and returns a list of strings, one per
frame that carries a `fault_label`, in the order the frames were given. Frames
with no `fault_label` contribute nothing to the list.

Each line is exactly what `loomcraft.reader.render` produces for the binding the
frame's `fault_label` names, together with that frame. For example, a frame at
pick 12 whose `fault_label` is `"cloth_temp"` renders as:

    pick 12: temp=20.4degC

If a frame's `fault_label` names no slot in the reader's harness, raise
`UnknownSlot` with that label.
"""

ORACLE = r'''"""Grade a fault_lines implementation."""

import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 5


def fail(kind, detail=""):
    if detail:
        sys.stdout.write(detail.rstrip() + "\n")
    sys.stdout.write("FAIL(%s)\n" % kind)
    sys.exit(1)


try:
    import loomcraft.harness as harness_mod
    from loomcraft import Slot, SlotLayout, Field, Pattern, Harness, Frame
    from loomcraft import FrameReader, UnknownSlot
except Exception:
    fail("correctness", traceback.format_exc())


def build(width):
    slots = []
    fields = []
    for i in range(width):
        label = "slot_%02d" % i
        slots.append(Slot(label, "N" if i % 2 else "rpm", i, 0.5 if i % 2 else 2.0))
        fields.append(Field("f%02d" % i, label, "newtons" if i % 2 else "revs/min"))
    layout = SlotLayout("wide", slots)
    pattern = Pattern("wide", fields)
    return Harness(layout, pattern)


def sample_frames(count, width, labelled):
    out = []
    for i in range(count):
        raw = [(i + j) % 97 for j in range(width)]
        label = None
        if labelled:
            label = "slot_%02d" % (i % width)
        out.append(Frame(i + 1, raw, label))
    return out


# ---- functional gate -------------------------------------------------------
try:
    harness = build(6)
    reader = FrameReader(harness)
    if not hasattr(reader, "fault_lines"):
        fail("correctness", "FrameReader has no fault_lines")

    frames = [
        Frame(1, [1, 2, 3, 4, 5, 6], "slot_00"),
        Frame(2, [1, 2, 3, 4, 5, 6], None),
        Frame(3, [10, 20, 30, 40, 50, 60], "slot_03"),
        Frame(4, [7, 7, 7, 7, 7, 7], ""),
        Frame(5, [0, 0, 0, 0, 0, 9], "slot_05"),
    ]
    got = list(reader.fault_lines(frames))
    want = [
        "pick 1: f00=2.0rpm",
        "pick 3: f03=20.0N",
        "pick 5: f05=4.5N",
    ]
    if got != want:
        fail("correctness", "expected %r\ngot      %r" % (want, got))

    if list(reader.fault_lines([])) != []:
        fail("correctness", "empty input should give an empty list")

    if list(reader.fault_lines([Frame(9, [1, 2, 3, 4, 5, 6], None)])) != []:
        fail("correctness", "unlabelled frames should contribute nothing")

    try:
        reader.fault_lines([Frame(9, [1, 2, 3, 4, 5, 6], "slot_99")])
    except UnknownSlot:
        pass
    except Exception:
        fail("correctness", "unknown label raised the wrong error\n" + traceback.format_exc())
    else:
        fail("correctness", "unknown label did not raise UnknownSlot")
except SystemExit:
    raise
except Exception:
    fail("correctness", traceback.format_exc())

# ---- efficiency measurement ------------------------------------------------
calls = [0]
original = harness_mod.binding_map_for


def counted(*args, **kwargs):
    calls[0] += 1
    return original(*args, **kwargs)


harness_mod.binding_map_for = counted

WIDTH = 48
COUNT = 240
try:
    workload_harness = build(WIDTH)
    workload_frames = sample_frames(COUNT, WIDTH, True)
    calls[0] = 0
    workload_reader = FrameReader(workload_harness)
    produced = list(workload_reader.fault_lines(workload_frames))
except Exception:
    harness_mod.binding_map_for = original
    fail("correctness", traceback.format_exc())
finally:
    harness_mod.binding_map_for = original

if len(produced) != COUNT:
    fail("correctness", "expected %d lines on the workload, got %d" % (COUNT, len(produced)))

observed = calls[0]
sys.stdout.write("binding_map_for calls: %d (threshold %d)\n" % (observed, THRESHOLD))
if observed <= THRESHOLD:
    sys.stdout.write("PASS(efficient)\n")
    sys.exit(0)
sys.stdout.write("FAIL(regressed)\n")
sys.exit(1)
'''

SPEC = dict(
    slug="loomcraft-fault-lines",
    language="Python",
    mechanism="cache",
    category="weaving",
    tags=["telemetry", "binding-map", "per-record-resolution", "reuse-trap", "textile"],
    instruction=INSTRUCTION,
    repo_files={
        "loomcraft/__init__.py": INIT_PY,
        "loomcraft/layout.py": LAYOUT_PY,
        "loomcraft/pattern.py": PATTERN_PY,
        "loomcraft/harness.py": HARNESS_PY,
        "loomcraft/reader.py": READER_PY,
        "loomcraft/mill.py": MILL_PY,
        "loomcraft/commission.py": COMMISSION_PY,
        "tests/__init__.py": "",
        "tests/fixtures.py": FIXTURES_PY,
        "tests/test_layout.py": TEST_LAYOUT_PY,
        "tests/test_harness.py": TEST_HARNESS_PY,
        "tests/test_reader.py": TEST_READER_PY,
        "README.md": README_MD,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)


if __name__ == "__main__":
    import json

    print(json.dumps({k: v for k, v in SPEC.items() if k != "repo_files"}, indent=2)[:400])
