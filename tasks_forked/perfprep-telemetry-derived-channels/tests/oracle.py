"""Grade the derived-channel feature on sondelink.

Run from the repository root:  python3 oracle.py
"""

import subprocess
import sys

THRESHOLD = 30


def fail(kind, detail):
    print(detail)
    print("FAIL(%s)" % kind)
    sys.exit(1)


# ---------------------------------------------------------------- gate

def run_suite():
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-q"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        fail("correctness", (proc.stdout + proc.stderr)[-3000:])


run_suite()

try:
    from sondelink.decode import Derived, FrameDecoder
    from sondelink.layout import Channel, FrameLayout, Group, UnknownChannel
except Exception as exc:  # noqa: BLE001
    fail("correctness", "import failed: %r" % (exc,))


def small_layout():
    return FrameLayout(
        "gate",
        [
            Channel("clock", "ms"),
            Group("env", [Channel("temp", "C", 0.01), Channel("rh", "pct", 0.1)]),
            Group("cell", [Channel("volt", "V", 0.001)], repeat=2),
        ],
    )


def check(cond, detail):
    if not cond:
        fail("correctness", detail)


layout = small_layout()
frame = (7, 2100, 450, 3700, 3600)

spread = Derived("cell.spread", "V", ("cell0.volt", "cell1.volt"), lambda a, b: a - b)
dew = Derived("env.dew", "C", ("env.temp", "env.rh"), lambda t, h: t - (100.0 - h) / 5.0)

dec = FrameDecoder(layout, select=["env.temp"], derived=[spread, dew])
rows = dec.decode(frame)
check(len(rows) == 3, "expected 3 readings, got %d" % len(rows))
check([r.name for r in rows] == ["env.temp", "cell.spread", "env.dew"],
      "wrong reading order: %r" % ([r.name for r in rows],))
check(abs(rows[1].value - 0.1) < 1e-9, "spread value %r" % (rows[1].value,))
check(rows[1].unit == "V", "spread unit %r" % (rows[1].unit,))
check(abs(rows[2].value - (21.0 - (100.0 - 45.0) / 5.0)) < 1e-9, "dew value %r" % (rows[2].value,))
check(rows[2].unit == "C", "dew unit %r" % (rows[2].unit,))

# argument order must follow the declared source order
rev = Derived("rev", "V", ("cell1.volt", "cell0.volt"), lambda a, b: a - b)
check(abs(FrameDecoder(layout, select=[], derived=[rev]).decode(frame)[0].value + 0.1) < 1e-9,
      "source order not honoured")

# default select still emits every channel, then the derived ones
rows = FrameDecoder(layout, derived=[spread]).decode(frame)
check([r.name for r in rows] ==
      ["clock", "env.temp", "env.rh", "cell0.volt", "cell1.volt", "cell.spread"],
      "default select broken: %r" % ([r.name for r in rows],))

# no derived specs -> untouched behaviour
check(len(FrameDecoder(layout).decode(frame)) == 5, "empty derived changed output")

# unknown source is rejected when the decoder is built
try:
    FrameDecoder(layout, derived=[Derived("bad", "V", ("cell9.volt",), lambda v: v)])
except UnknownChannel:
    pass
except Exception as exc:  # noqa: BLE001
    fail("correctness", "unknown source raised %r" % (exc,))
else:
    fail("correctness", "unknown source was accepted")

# decode_all carries derived readings too
many = FrameDecoder(layout, select=["clock"], derived=[spread]).decode_all([frame, frame])
check(len(many) == 2 and [r.name for r in many[0]] == ["clock", "cell.spread"],
      "decode_all broken: %r" % (many,))

# a zero-source derived channel is still a constant per frame
zero = Derived("marker", "flag", (), lambda: 1.0)
check(FrameDecoder(layout, select=[], derived=[zero]).decode(frame)[0].value == 1.0,
      "zero-source derived broken")


# ------------------------------------------------------------ workload

import sondelink.layout as layout_mod

_original = layout_mod.FrameLayout.channels
_hits = [0]


def _counted(self):
    _hits[0] += 1
    return _original.fget(self)


layout_mod.FrameLayout.channels = property(_counted)

banks = []
for bank in range(8):
    banks.append(
        Group(
            "bay%d" % bank,
            [Channel("s%02d" % k, "C", 0.01, 0.5) for k in range(15)],
        )
    )
big = FrameLayout("wide", banks)
frames = [tuple((i * 31 + s * 7) % 4096 for s in range(120)) for i in range(150)]

specs = [
    Derived("delta", "C", ("bay0.s00", "bay7.s14", "bay3.s07"), lambda a, b, c: a - b + c),
    Derived("mid", "C", ("bay1.s03", "bay5.s09", "bay2.s11"), lambda a, b, c: (a + b + c) / 3.0),
]

decoder = FrameDecoder(big, select=["bay0.s00", "bay4.s04"], derived=specs)
rows = decoder.decode_all(frames)

layout_mod.FrameLayout.channels = _original

if len(rows) != 150 or len(rows[0]) != 4:
    fail("correctness", "workload shape %r" % ([len(rows), len(rows[0]) if rows else 0],))

observed = _hits[0]
print("layout expansions on the workload: %d (threshold %d)" % (observed, THRESHOLD))

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
