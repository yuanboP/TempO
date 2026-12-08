"""Grade a patch that adds StitchStudio.preview_source."""

import subprocess
import sys

LIMIT = 3
FRAMES = 40

SOURCE_A = """
thread crimson
move 4 4
run 10 0
satin 0 6
repeat 5 3 1
thread indigo
fill 20 12 4
run 2 2
"""

SOURCE_B = """
thread gold
run 6 0
satin 0 9
repeat 3 5 0
"""


def fail(reason, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


def gate():
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-q", "-s", "tests", "-t", "."],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        fail("correctness", (proc.stdout + proc.stderr)[-2500:])


gate()

try:
    import stitchcraft.compiler as compiler
    from stitchcraft.errors import PatternError
    from stitchcraft.library import PatternLibrary
    from stitchcraft.studio import Placement, StitchStudio
except Exception as exc:  # pragma: no cover
    fail("correctness", "import failed: %r" % (exc,))

if not hasattr(StitchStudio, "preview_source"):
    fail("correctness", "StitchStudio has no preview_source")

try:
    library = PatternLibrary({"anchor": SOURCE_A, "other": SOURCE_B})
    studio = StitchStudio(library)

    for placement in (Placement(), Placement(3, 4), Placement(-2, 9, True)):
        got = studio.preview_source(SOURCE_A, placement)
        want = studio.preview("anchor", placement)
        assert got == want, "placement %r: %r != %r" % (placement, got, want)

    assert studio.preview_source(SOURCE_A) == studio.preview("anchor")

    other = studio.preview_source(SOURCE_B, Placement(1, 1))
    assert other == studio.preview("other", Placement(1, 1)), "second source wrong"
    assert other.digest != studio.preview_source(SOURCE_A, Placement(1, 1)).digest

    edited = SOURCE_A + "run 7 3\nsatin 1 1\n"
    library.register("edited", edited)
    assert studio.preview_source(edited, Placement(2, 2)) == studio.preview(
        "edited", Placement(2, 2)
    ), "edited source not reflected"

    again = studio.preview_source(SOURCE_A, Placement(3, 4))
    assert again == studio.preview("anchor", Placement(3, 4)), "stale after edit"

    for bad in ("wibble 1 2", "# nothing\n", "run left right"):
        try:
            studio.preview_source(bad)
        except PatternError:
            pass
        else:
            fail("correctness", "bad source accepted: %r" % (bad,))
except AssertionError as exc:
    fail("correctness", "behaviour mismatch: %s" % (exc,))
except SystemExit:
    raise
except Exception as exc:
    fail("correctness", "raised %r" % (exc,))

original = compiler.build_program
seen = {"n": 0}


def counted(*args, **kwargs):
    seen["n"] += 1
    return original(*args, **kwargs)


compiler.build_program = counted
try:
    fresh = StitchStudio(PatternLibrary())
    for frame in range(FRAMES):
        fresh.preview_source(SOURCE_A, Placement(frame, frame % 7))
finally:
    compiler.build_program = original

print("build_program calls over %d scratch frames: %d (threshold <= %d)"
      % (FRAMES, seen["n"], LIMIT))

if seen["n"] <= LIMIT:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
    sys.exit(1)
