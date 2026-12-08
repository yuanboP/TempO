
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
