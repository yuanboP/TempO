#!/usr/bin/env python3
"""Grade chandler/cues.py: CueSheet.render()."""

import os
import subprocess
import sys
import traceback

sys.path.insert(0, os.getcwd())

THRESHOLD = 4


def fail_correctness(reason):
    print("detail: " + reason)
    print("FAIL(correctness)")
    sys.exit(1)


# ---- functional gate: the package's own tests must still pass ----------------
proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
    capture_output=True, text=True)
if proc.returncode != 0:
    fail_correctness("package tests failed:\n" + (proc.stderr or proc.stdout)[-2000:])

# ---- instrument from outside, before the feature module is imported ----------
try:
    import chandler.spectrum as spectrum
except Exception:
    fail_correctness("cannot import chandler.spectrum:\n" + traceback.format_exc())

CALLS = {"n": 0}
_real_build = spectrum.build_gamut


def _counting_build(profile):
    CALLS["n"] += 1
    return _real_build(profile)


spectrum.build_gamut = _counting_build

try:
    from chandler.cues import CueLine, CueSheet
    from chandler.errors import UnknownTint
    from chandler.fixtures import HOUSE, house_rig
    from chandler.levels import clamp_level, watt_draw
    from chandler.lookup import resolve_tint
    from chandler.rows import RenderedRow
    from chandler.spectrum import TINT_NAMES
except Exception:
    fail_correctness("cannot import package:\n" + traceback.format_exc())

FIXTURE_NAMES = sorted(HOUSE)


def make_lines(count):
    lines = []
    for i in range(count):
        lines.append(CueLine(
            cue="Q%d" % (i // 4 + 1),
            fixture=FIXTURE_NAMES[i % len(FIXTURE_NAMES)],
            tint=TINT_NAMES[(i * 7) % len(TINT_NAMES)],
            level=(i * 13) % 140 - 10,
        ))
    return lines


def expected_rows(rig, lines):
    out = []
    for line in lines:
        swatch = resolve_tint(rig.profile_name, line.tint)
        level = clamp_level(line.level)
        out.append(RenderedRow(
            cue=line.cue,
            fixture=line.fixture,
            tint=line.tint,
            hex=swatch.hex,
            level=level,
            watts=round(watt_draw(rig.watts_for(line.fixture), level), 2),
        ))
    return out


# ---- functional gate: render() itself ---------------------------------------
try:
    rig = house_rig("led-array")
    if not hasattr(CueSheet, "render"):
        fail_correctness("CueSheet has no render()")

    lines = make_lines(11)
    got = CueSheet(rig, lines).render()
    if not isinstance(got, list):
        fail_correctness("render() must return a list, got " + type(got).__name__)
    want = expected_rows(rig, lines)
    if len(got) != len(want):
        fail_correctness("render() returned %d rows, expected %d" % (len(got), len(want)))
    for index, (a, b) in enumerate(zip(got, want)):
        for field in ("cue", "fixture", "tint", "hex", "level", "watts"):
            if getattr(a, field, None) != getattr(b, field):
                fail_correctness("row %d field %r: got %r expected %r"
                                 % (index, field, getattr(a, field, None), getattr(b, field)))

    empty = CueSheet(rig, []).render()
    if list(empty) != []:
        fail_correctness("render() on an empty sheet must return []")

    other = house_rig("arc-follow")
    if CueSheet(other, lines).render()[0].hex == got[0].hex:
        fail_correctness("render() ignores the rig's profile")

    bad = [CueLine("Q9", FIXTURE_NAMES[0], "puce-99", 50)]
    try:
        CueSheet(rig, bad).render()
    except UnknownTint as exc:
        if getattr(exc, "tint", None) != "puce-99":
            fail_correctness("UnknownTint carries %r" % (getattr(exc, "tint", None),))
    except Exception:
        fail_correctness("unknown tint raised the wrong error:\n" + traceback.format_exc())
    else:
        fail_correctness("unknown tint did not raise UnknownTint")

    # existing behaviour must be untouched
    sheet = CueSheet(rig, lines)
    if sheet.cues() != CueSheet(rig, lines).cues():
        fail_correctness("cues() changed")
    if sheet.spot_check("rose-17") != rig.gamut["rose-17"].hex:
        fail_correctness("spot_check() changed")
except SystemExit:
    raise
except Exception:
    fail_correctness("render() blew up:\n" + traceback.format_exc())

# ---- measurement: first use of the workload ---------------------------------
WORKLOAD_LINES = 40
CALLS["n"] = 0
work_rig = house_rig("led-array")
rows = CueSheet(work_rig, make_lines(WORKLOAD_LINES)).render()
observed = CALLS["n"]

if len(rows) != WORKLOAD_LINES:
    fail_correctness("workload render() returned %d rows" % len(rows))

print("gamut builds: %d (threshold: <= %d, cue lines: %d)"
      % (observed, THRESHOLD, WORKLOAD_LINES))
if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
