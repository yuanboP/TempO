"""Grade a fault_lines implementation."""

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
