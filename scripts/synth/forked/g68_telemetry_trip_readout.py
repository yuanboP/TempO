"""Benchmark task: sonde telemetry -- per-frame trip readout.

Forked contract: a layout object memoises an expensive name->slot table for its
existing consumers; a new feature resolves a reference per frame and the obvious
implementation reaches the table through a one-shot helper that rebuilds it.
"""

# --------------------------------------------------------------------------
# repository files (pre-change)
# --------------------------------------------------------------------------

INIT_PY = '''\
"""Decoding for recorded wireline passes."""

from .layout import Channel, Slot, ToolString, resolve_channel
from .frames import Frame, split_pass
from .registry import ToolRegistry, DuplicateTool, UnknownChannel

__all__ = [
    "Channel",
    "Slot",
    "ToolString",
    "resolve_channel",
    "Frame",
    "split_pass",
    "ToolRegistry",
    "DuplicateTool",
    "UnknownChannel",
]
'''

LAYOUT_PY = '''\
"""Tool-string layouts: the channel table a sonde reports on the wire."""

from dataclasses import dataclass
from functools import cached_property


@dataclass(frozen=True)
class Channel:
    """One measurement a sonde puts in every frame."""

    name: str
    code: str
    width: int
    scale: float = 1.0
    zero: float = 0.0
    signed: bool = False


@dataclass(frozen=True)
class Slot:
    """Where a channel sits inside a frame payload, and how to scale it."""

    offset: int
    width: int
    scale: float
    zero: float
    signed: bool


def compute_slots(channels):
    """Byte slots for `channels`, keyed by channel name.

    Sondes pack widest-first so every reading lands on its natural boundary;
    the declaration order only breaks ties between equal widths.
    """
    order = sorted(range(len(channels)), key=lambda i: (-channels[i].width, i))
    placed = {}
    cursor = 0
    for i in order:
        ch = channels[i]
        cursor += (-cursor) % ch.width
        placed[ch.name] = Slot(cursor, ch.width, ch.scale, ch.zero, ch.signed)
        cursor += ch.width
    return placed


def compute_codes(channels):
    """Sonde code -> channel name for `channels`."""
    return {ch.code: ch.name for ch in channels}


class ToolString(object):
    """A named stack of sondes, declaring the channels one frame carries."""

    def __init__(self, name, channels):
        self.name = name
        self.channels = tuple(channels)

    @cached_property
    def slots(self):
        """Byte slots for this tool string, keyed by channel name."""
        return compute_slots(self.channels)

    @cached_property
    def codes(self):
        """Sonde code -> channel name for this tool string."""
        return compute_codes(self.channels)

    @cached_property
    def frame_width(self):
        """Payload length of one frame, padded to a four-byte boundary."""
        end = max(s.offset + s.width for s in self.slots.values())
        return end + (-end % 4)

    def __len__(self):
        return len(self.channels)

    def __repr__(self):
        return "ToolString(%r, %d channels)" % (self.name, len(self.channels))


def resolve_channel(channels, ref):
    """Return ``(name, slot)`` for `ref`, a channel name or a sonde code."""
    slots = compute_slots(channels)
    if ref in slots:
        return ref, slots[ref]
    name = compute_codes(channels)[ref]
    return name, slots[name]
'''

FRAMES_PY = '''\
"""Frames as they come off the surface recorder."""

import struct
from dataclasses import dataclass

HEADER = ">f4s"
HEADER_SIZE = 8


@dataclass(frozen=True)
class Frame:
    """One recorded frame: measured depth, trip field, raw payload."""

    depth: float
    trip: str
    payload: bytes


def pack_frame(depth, trip, payload):
    """A frame rendered back to the on-disk record."""
    stamp = trip.encode("ascii").ljust(4)[:4]
    return struct.pack(HEADER, depth, stamp) + payload


def split_pass(blob, frame_width):
    """Frames carved out of one recorded pass."""
    stride = HEADER_SIZE + frame_width
    frames = []
    for off in range(0, len(blob) - stride + 1, stride):
        depth, stamp = struct.unpack_from(HEADER, blob, off)
        payload = blob[off + HEADER_SIZE:off + stride]
        frames.append(Frame(depth, stamp.decode("ascii").strip(), payload))
    return frames


def depth_range(frames):
    """Shallowest and deepest measured depth in `frames`."""
    if not frames:
        return None
    depths = [f.depth for f in frames]
    return (min(depths), max(depths))
'''

DECODE_PY = '''\
"""Turning frame payloads into calibrated readings."""

import struct

from .layout import resolve_channel

_FORMATS = {
    (1, False): ">B",
    (1, True): ">b",
    (2, False): ">H",
    (2, True): ">h",
    (4, False): ">I",
    (4, True): ">i",
}


def unpack_slot(payload, slot):
    """Calibrated value of `slot` inside one frame payload."""
    fmt = _FORMATS[(slot.width, slot.signed)]
    raw = struct.unpack_from(fmt, payload, slot.offset)[0]
    return raw * slot.scale + slot.zero


def read_channel(layout, payload, name):
    """Calibrated value of channel `name` in one frame payload."""
    return unpack_slot(payload, layout.slots[name])


def decode_frame(layout, payload):
    """Every channel of one frame, keyed by channel name."""
    return {name: unpack_slot(payload, slot)
            for name, slot in layout.slots.items()}


def decode_pass(layout, frames):
    """``(depth, readings)`` for every frame of a pass."""
    return [(f.depth, decode_frame(layout, f.payload)) for f in frames]


def channel_series(layout, frames, name):
    """``(depth, value)`` for one channel across a pass."""
    slot = layout.slots[name]
    return [(f.depth, unpack_slot(f.payload, slot)) for f in frames]


def peek(layout, payload, ref):
    """Calibrated value of `ref` -- a name or a sonde code -- in one frame."""
    _name, slot = resolve_channel(layout.channels, ref)
    return unpack_slot(payload, slot)
'''

CALIB_PY = '''\
"""Corrections applied to a decoded pass."""


def full_scale(layout, name):
    """Lowest and highest value channel `name` can report."""
    slot = layout.slots[name]
    top = (1 << (8 * slot.width - (1 if slot.signed else 0))) - 1
    bottom = -(top + 1) if slot.signed else 0
    return (bottom * slot.scale + slot.zero, top * slot.scale + slot.zero)


def clamp_series(layout, name, series):
    """A series with every value pulled back inside the channel's range."""
    low, high = full_scale(layout, name)
    return [(depth, min(max(value, low), high)) for depth, value in series]


def shift_zero(layout, name, series, offset):
    """A series with a surface-measured zero offset applied."""
    slot = layout.slots[name]
    step = slot.scale
    return [(depth, value + offset * step) for depth, value in series]


def resample(series, step):
    """One reading per `step` of measured depth, keeping the first of each bin."""
    out = []
    last = None
    for depth, value in series:
        bin_ = int(depth // step)
        if bin_ != last:
            out.append((depth, value))
            last = bin_
    return out
'''

REGISTRY_PY = '''\
"""The tool strings a logging truck is rigged for."""

from .layout import ToolString, resolve_channel


class DuplicateTool(Exception):
    """Raised when a tool string is declared twice."""


class UnknownChannel(Exception):
    """Raised when a declaration mentions a channel it does not carry."""


class ToolRegistry(object):
    """Tool strings keyed by name, with their declared trip channels."""

    def __init__(self):
        self._tools = {}
        self._trips = {}

    def declare(self, name, channels, trips=()):
        """Register a tool string and the channels it may trip on."""
        if name in self._tools:
            raise DuplicateTool(name)
        stamped = []
        for ref in trips:
            try:
                channel, _slot = resolve_channel(channels, ref)
            except KeyError:
                raise UnknownChannel("%s: %s" % (name, ref)) from None
            stamped.append(channel)
        tool = ToolString(name, channels)
        self._tools[name] = tool
        self._trips[name] = tuple(stamped)
        return tool

    def get(self, name):
        return self._tools[name]

    def trips(self, name):
        return self._trips[name]

    def names(self):
        return sorted(self._tools)

    def __contains__(self, name):
        return name in self._tools

    def __len__(self):
        return len(self._tools)
'''

REPORT_PY = '''\
"""Printable summaries of a tool string and a pass."""

from .frames import depth_range
from .layout import resolve_channel


def slot_table(layout, refs):
    """A fixed-width table of the slots behind `refs`."""
    rows = []
    for ref in refs:
        name, slot = resolve_channel(layout.channels, ref)
        rows.append("%-16s @%3d x%d" % (name, slot.offset, slot.width))
    return "\\n".join(rows)


def pass_header(layout, frames):
    """A one-paragraph description of a recorded pass."""
    span = depth_range(frames)
    where = "empty" if span is None else "%.1f to %.1f" % span
    return "%s: %d channels, %d byte frames, %d frames, %s" % (
        layout.name, len(layout), layout.frame_width, len(frames), where)


def trip_counts(frames):
    """How many frames each trip reference appears on."""
    counts = {}
    for frame in frames:
        if frame.trip:
            counts[frame.trip] = counts.get(frame.trip, 0) + 1
    return counts
'''

TEST_LAYOUT_PY = '''\
import unittest

from sonde.layout import Channel, ToolString, compute_codes, compute_slots, resolve_channel

CHANNELS = [
    Channel("gamma_total", "G001", 2, 0.25),
    Channel("tension", "T001", 1, 1.0),
    Channel("resistivity", "R001", 4, 0.001),
    Channel("cable_speed", "S001", 2, 0.5, signed=True),
]


class SlotTest(unittest.TestCase):
    def test_widest_first_packing(self):
        slots = compute_slots(CHANNELS)
        self.assertEqual(slots["resistivity"].offset, 0)
        self.assertEqual(slots["gamma_total"].offset, 4)
        self.assertEqual(slots["cable_speed"].offset, 6)
        self.assertEqual(slots["tension"].offset, 8)

    def test_slots_carry_calibration(self):
        slot = compute_slots(CHANNELS)["gamma_total"]
        self.assertEqual(slot.scale, 0.25)
        self.assertFalse(slot.signed)

    def test_codes(self):
        self.assertEqual(compute_codes(CHANNELS)["R001"], "resistivity")


class ToolStringTest(unittest.TestCase):
    def setUp(self):
        self.tool = ToolString("triple-combo", CHANNELS)

    def test_frame_width_is_padded(self):
        self.assertEqual(self.tool.frame_width, 12)

    def test_len_and_repr(self):
        self.assertEqual(len(self.tool), 4)
        self.assertIn("triple-combo", repr(self.tool))

    def test_slots_match_module_helper(self):
        self.assertEqual(self.tool.slots, compute_slots(CHANNELS))


class ResolveTest(unittest.TestCase):
    def test_by_name(self):
        name, slot = resolve_channel(CHANNELS, "tension")
        self.assertEqual(name, "tension")
        self.assertEqual(slot.width, 1)

    def test_by_code(self):
        name, slot = resolve_channel(CHANNELS, "S001")
        self.assertEqual(name, "cable_speed")
        self.assertTrue(slot.signed)

    def test_unknown(self):
        with self.assertRaises(KeyError):
            resolve_channel(CHANNELS, "nope")


if __name__ == "__main__":
    unittest.main()
'''

TEST_DECODE_PY = '''\
import struct
import unittest

from sonde.calib import clamp_series, full_scale, resample, shift_zero
from sonde.decode import (channel_series, decode_frame, decode_pass, peek,
                          read_channel, unpack_slot)
from sonde.frames import Frame, pack_frame, split_pass
from sonde.layout import Channel, ToolString

CHANNELS = [
    Channel("gamma_total", "G001", 2, 0.25),
    Channel("tension", "T001", 1, 1.0),
    Channel("resistivity", "R001", 4, 0.001),
    Channel("cable_speed", "S001", 2, 0.5, signed=True),
]
TOOL = ToolString("triple-combo", CHANNELS)


def payload(res, gamma, speed, tension):
    return struct.pack(">IHhB", res, gamma, speed, tension) + b"\\x00" * 3


class DecodeTest(unittest.TestCase):
    def setUp(self):
        self.buf = payload(2000, 400, -20, 33)

    def test_read_channel(self):
        self.assertAlmostEqual(read_channel(TOOL, self.buf, "gamma_total"), 100.0)
        self.assertAlmostEqual(read_channel(TOOL, self.buf, "resistivity"), 2.0)
        self.assertAlmostEqual(read_channel(TOOL, self.buf, "cable_speed"), -10.0)

    def test_decode_frame(self):
        readings = decode_frame(TOOL, self.buf)
        self.assertEqual(sorted(readings), sorted(c.name for c in CHANNELS))
        self.assertAlmostEqual(readings["tension"], 33.0)

    def test_peek_accepts_code(self):
        self.assertAlmostEqual(peek(TOOL, self.buf, "G001"), 100.0)
        self.assertAlmostEqual(peek(TOOL, self.buf, "gamma_total"), 100.0)

    def test_unpack_slot(self):
        self.assertAlmostEqual(unpack_slot(self.buf, TOOL.slots["tension"]), 33.0)


class PassTest(unittest.TestCase):
    def setUp(self):
        blob = b"".join([
            pack_frame(100.0, "", payload(1000, 400, 10, 5)),
            pack_frame(100.5, "G001", payload(1000, 800, 10, 6)),
            pack_frame(101.0, "tension", payload(1000, 200, 10, 7)),
        ])
        self.frames = split_pass(blob, TOOL.frame_width)

    def test_split_pass(self):
        self.assertEqual(len(self.frames), 3)
        self.assertEqual(self.frames[0].trip, "")
        self.assertEqual(self.frames[1].trip, "G001")
        self.assertAlmostEqual(self.frames[2].depth, 101.0)

    def test_decode_pass(self):
        rows = decode_pass(TOOL, self.frames)
        self.assertEqual(len(rows), 3)
        self.assertAlmostEqual(rows[1][1]["gamma_total"], 200.0)

    def test_channel_series(self):
        series = channel_series(TOOL, self.frames, "gamma_total")
        self.assertEqual([round(v, 3) for _d, v in series], [100.0, 200.0, 50.0])


class CalibTest(unittest.TestCase):
    def test_full_scale(self):
        low, high = full_scale(TOOL, "tension")
        self.assertEqual(low, 0.0)
        self.assertEqual(high, 255.0)
        low, high = full_scale(TOOL, "cable_speed")
        self.assertEqual(low, -16384.0)

    def test_clamp_series(self):
        out = clamp_series(TOOL, "tension", [(0.0, 900.0), (1.0, -5.0)])
        self.assertEqual(out, [(0.0, 255.0), (1.0, 0.0)])

    def test_shift_zero(self):
        out = shift_zero(TOOL, "gamma_total", [(0.0, 10.0)], 4)
        self.assertAlmostEqual(out[0][1], 11.0)

    def test_resample(self):
        out = resample([(0.1, 1), (0.4, 2), (1.2, 3), (1.9, 4)], 1.0)
        self.assertEqual(out, [(0.1, 1), (1.2, 3)])


if __name__ == "__main__":
    unittest.main()
'''

TEST_REGISTRY_PY = '''\
import unittest

from sonde.frames import Frame
from sonde.layout import Channel
from sonde.registry import DuplicateTool, ToolRegistry, UnknownChannel
from sonde.report import pass_header, slot_table, trip_counts

CHANNELS = [
    Channel("gamma_total", "G001", 2, 0.25),
    Channel("tension", "T001", 1, 1.0),
    Channel("resistivity", "R001", 4, 0.001),
]


class RegistryTest(unittest.TestCase):
    def setUp(self):
        self.reg = ToolRegistry()

    def test_declare_normalises_trips(self):
        self.reg.declare("combo", CHANNELS, ["G001", "tension"])
        self.assertEqual(self.reg.trips("combo"), ("gamma_total", "tension"))
        self.assertIn("combo", self.reg)
        self.assertEqual(len(self.reg), 1)

    def test_declare_returns_tool(self):
        tool = self.reg.declare("combo", CHANNELS)
        self.assertEqual(tool.frame_width, 8)
        self.assertIs(self.reg.get("combo"), tool)

    def test_duplicate(self):
        self.reg.declare("combo", CHANNELS)
        with self.assertRaises(DuplicateTool):
            self.reg.declare("combo", CHANNELS)

    def test_unknown_trip(self):
        with self.assertRaises(UnknownChannel):
            self.reg.declare("combo", CHANNELS, ["porosity"])

    def test_names(self):
        self.reg.declare("b", CHANNELS)
        self.reg.declare("a", CHANNELS)
        self.assertEqual(self.reg.names(), ["a", "b"])


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.tool = ToolRegistry().declare("combo", CHANNELS)

    def test_slot_table(self):
        text = slot_table(self.tool, ["G001", "resistivity"])
        lines = text.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith("gamma_total"))
        self.assertIn("@  0", lines[1])

    def test_pass_header(self):
        frames = [Frame(10.0, "", b""), Frame(11.0, "G001", b"")]
        text = pass_header(self.tool, frames)
        self.assertIn("combo", text)
        self.assertIn("2 frames", text)
        self.assertIn("10.0 to 11.0", text)

    def test_trip_counts(self):
        frames = [Frame(1.0, "", b""), Frame(2.0, "G001", b""), Frame(3.0, "G001", b"")]
        self.assertEqual(trip_counts(frames), {"G001": 2})


if __name__ == "__main__":
    unittest.main()
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''
"""Grader for the trip-readout feature."""

import struct
import sys

sys.path.insert(0, ".")

from sonde import decode as decode_mod
from sonde import layout as layout_mod
from sonde.frames import Frame
from sonde.layout import Channel, ToolString

WIDTHS = [(4, False), (2, False), (2, True), (1, False), (4, True), (1, True)]


def make_channels(n):
    channels = []
    for i in range(n):
        width, signed = WIDTHS[i % len(WIDTHS)]
        channels.append(Channel(
            name="curve_%03d" % i,
            code="C%03d" % i,
            width=width,
            scale=0.5 + (i % 4) * 0.25,
            zero=float(i % 3),
            signed=signed,
        ))
    return channels


def make_frames(tool, n):
    names = [c.name for c in tool.channels]
    codes = [c.code for c in tool.channels]
    frames = []
    for i in range(n):
        payload = bytes((i * 7 + j * 13) % 251 for j in range(tool.frame_width))
        if i % 5 == 0:
            trip = ""
        elif i % 5 in (1, 2):
            trip = names[i % len(names)]
        else:
            trip = codes[i % len(codes)]
        frames.append(Frame(1000.0 + i * 0.5, trip, payload))
    return frames


def fail(kind, message):
    print("%s: %s" % (kind, message))
    sys.exit(1)


trip_readout = getattr(decode_mod, "trip_readout", None)
if trip_readout is None:
    fail("FAIL(correctness)", "sonde.decode.trip_readout is missing")

# ---------------------------------------------------------------- correctness
small = ToolString("gate", make_channels(7))
frames = make_frames(small, 24)

try:
    got = trip_readout(small, frames)
except Exception as exc:  # noqa: BLE001
    fail("FAIL(correctness)", "trip_readout raised %r" % (exc,))

expected = []
for frame in frames:
    if not frame.trip:
        continue
    name, slot = layout_mod.resolve_channel(small.channels, frame.trip)
    expected.append((frame.depth, name, decode_mod.unpack_slot(frame.payload, slot)))

if not isinstance(got, list):
    fail("FAIL(correctness)", "expected a list, got %r" % (type(got).__name__,))
if len(got) != len(expected):
    fail("FAIL(correctness)",
         "expected %d rows, got %d" % (len(expected), len(got)))
for i, (want, have) in enumerate(zip(expected, got)):
    have = tuple(have)
    if len(have) != 3:
        fail("FAIL(correctness)", "row %d is not a 3-tuple: %r" % (i, have))
    if abs(have[0] - want[0]) > 1e-6:
        fail("FAIL(correctness)", "row %d depth %r != %r" % (i, have[0], want[0]))
    if have[1] != want[1]:
        fail("FAIL(correctness)",
             "row %d channel %r != %r" % (i, have[1], want[1]))
    if abs(have[2] - want[2]) > 1e-6:
        fail("FAIL(correctness)", "row %d value %r != %r" % (i, have[2], want[2]))

blank_only = [Frame(1.0, "", b"\x00" * small.frame_width)]
if trip_readout(small, blank_only) != []:
    fail("FAIL(correctness)", "blank trip fields must be skipped")
if trip_readout(small, []) != []:
    fail("FAIL(correctness)", "an empty pass must give an empty readout")

bad = [Frame(1.0, "no_such_curve", b"\x00" * small.frame_width)]
try:
    trip_readout(small, bad)
except KeyError:
    pass
except Exception as exc:  # noqa: BLE001
    fail("FAIL(correctness)", "unknown trip raised %r, expected KeyError" % (exc,))
else:
    fail("FAIL(correctness)", "unknown trip did not raise KeyError")

# ------------------------------------------------------------------- counting
FRAMES = 300
THRESHOLD = 30

original = layout_mod.compute_slots
calls = {"n": 0}


def counting(channels):
    calls["n"] += 1
    return original(channels)


patched = []
for module in (layout_mod, decode_mod, sys.modules.get("sonde.registry"),
               sys.modules.get("sonde.report"), sys.modules.get("sonde")):
    if module is not None and getattr(module, "compute_slots", None) is original:
        module.compute_slots = counting
        patched.append(module)

big = ToolString("count", make_channels(48))
work = make_frames(big, FRAMES)

try:
    rows = trip_readout(big, work)
finally:
    for module in patched:
        module.compute_slots = original

observed = calls["n"]
stamped = sum(1 for f in work if f.trip)
print("frames: %d (%d stamped)" % (FRAMES, stamped))
print("compute_slots calls: %d (threshold <= %d)" % (observed, THRESHOLD))

if len(rows) != stamped:
    fail("FAIL(correctness)",
         "workload gave %d rows, expected %d" % (len(rows), stamped))

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

# --------------------------------------------------------------------------
# reference implementations (self-applying scripts)
# --------------------------------------------------------------------------

_APPLIER = r'''
"""Self-applying reference: appends trip_readout to sonde/decode.py."""

import io
import os

BODY = %r

path = os.path.join("sonde", "decode.py")
with io.open(path, "r", encoding="utf-8") as fh:
    source = fh.read()
if "def trip_readout(" in source:
    raise SystemExit("trip_readout already present in %%s" %% path)
with io.open(path, "w", encoding="utf-8") as fh:
    fh.write(source.rstrip("\n") + "\n\n" + BODY)
print("patched %%s" %% path)
'''

CAREFUL_BODY = '''\
def trip_readout(layout, frames):
    """``(depth, channel, value)`` for every frame with a stamped trip."""
    slots = layout.slots
    codes = layout.codes
    readout = []
    for frame in frames:
        ref = frame.trip
        if not ref:
            continue
        name = ref if ref in slots else codes[ref]
        readout.append((frame.depth, name, unpack_slot(frame.payload, slots[name])))
    return readout
'''

NAIVE_BODY = '''\
def trip_readout(layout, frames):
    """``(depth, channel, value)`` for every frame with a stamped trip."""
    readout = []
    for frame in frames:
        ref = frame.trip
        if not ref:
            continue
        name, slot = resolve_channel(layout.channels, ref)
        readout.append((frame.depth, name, unpack_slot(frame.payload, slot)))
    return readout
'''

CAREFUL = _APPLIER % CAREFUL_BODY
NAIVE = _APPLIER % NAIVE_BODY

INSTRUCTION = """\
## Trip readout for a recorded pass

Every frame in a pass carries a *trip* field in its header. When a channel crosses
its alarm threshold downhole the sonde stamps that channel's reference into the
field; on quiet frames the field is blank. Which reference gets stamped depends on
the firmware build running on the tool, so it is sometimes the channel's name and
sometimes the four-character sonde code for the same channel.

Add `trip_readout(layout, frames)` to `sonde/decode.py`.

* Return a list of `(depth, channel_name, value)` tuples -- one per frame whose
  trip field is non-blank, in frame order.
* `channel_name` is the channel's name, even on frames that stamped the code.
* `value` is that channel's reading in that frame, calibrated exactly as
  `decode_frame` reports it.
* A trip field naming nothing in the layout raises `KeyError`.
"""

SPEC = dict(
    slug="telemetry-trip-readout",
    language="Python",
    mechanism="memo",
    category="telemetry",
    tags=["sonde", "wireline", "frames", "layout", "name-resolution"],
    instruction=INSTRUCTION,
    repo_files={
        "sonde/__init__.py": INIT_PY,
        "sonde/layout.py": LAYOUT_PY,
        "sonde/frames.py": FRAMES_PY,
        "sonde/decode.py": DECODE_PY,
        "sonde/calib.py": CALIB_PY,
        "sonde/registry.py": REGISTRY_PY,
        "sonde/report.py": REPORT_PY,
        "tests/__init__.py": "",
        "tests/test_layout.py": TEST_LAYOUT_PY,
        "tests/test_decode.py": TEST_DECODE_PY,
        "tests/test_registry.py": TEST_REGISTRY_PY,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
