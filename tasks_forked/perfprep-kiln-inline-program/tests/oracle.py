"""Grader for the plan-inline feature.

Correctness first, then a single counted workload.
"""

import os
import sys
import traceback

sys.path.insert(0, os.getcwd())

REPEATS = 12
THRESHOLD = 3

INLINE = "\n".join(
    [
        "# one-off test tile firing",
        "ramp 120 45",
        "hold 25",
        "repeat 4",
        "  ramp 700 90",
        "  hold 10",
        "  ramp 640 60",
        "end",
        "soak 1180 130 30",
    ]
)


def fail(reason, detail=""):
    if detail:
        sys.stdout.write(detail.rstrip() + "\n")
    sys.stdout.write("FAIL(%s)\n" % reason)
    sys.exit(1)


try:
    from kilnworks import programs
    from kilnworks.controller import KilnController
    from kilnworks.library import ProgramLibrary, default_library
    from kilnworks.plans import Plan
except Exception:
    fail("correctness", traceback.format_exc())

if not hasattr(KilnController, "plan_inline"):
    fail("correctness", "KilnController has no plan_inline")

# ---------------------------------------------------------------- correctness
try:
    shelf = default_library()
    kiln = KilnController(shelf)

    inline_plan = kiln.plan_inline(INLINE)
    if not isinstance(inline_plan, Plan):
        fail("correctness", "plan_inline returned %r" % type(inline_plan))

    # A program given as text must plan exactly as the same text on the shelf.
    mirror_shelf = ProgramLibrary()
    mirror_shelf.register("mirror", INLINE)
    mirror_plan = KilnController(mirror_shelf).plan("mirror")
    if inline_plan != mirror_plan:
        fail(
            "correctness",
            "inline plan differs from the shelf plan for the same source\n"
            "  inline: steps=%d peak=%s minutes=%s energy=%s digest=%s\n"
            "  shelf : steps=%d peak=%s minutes=%s energy=%s digest=%s"
            % (
                len(inline_plan.steps), inline_plan.peak_c,
                inline_plan.total_minutes, inline_plan.energy_kwh,
                inline_plan.digest,
                len(mirror_plan.steps), mirror_plan.peak_c,
                mirror_plan.total_minutes, mirror_plan.energy_kwh,
                mirror_plan.digest,
            ),
        )

    if inline_plan != kiln.plan_inline(INLINE):
        fail("correctness", "repeated plan_inline calls disagree")

    if kiln.plan_inline(INLINE) != KilnController(default_library()).plan_inline(INLINE):
        fail("correctness", "plan_inline disagrees across controllers")

    if shelf.names() != ["anneal-thick", "bisque-04", "glaze-6"]:
        fail("correctness", "plan_inline changed the shelf: %r" % shelf.names())

    other = kiln.plan_inline("ramp 300 60\nhold 15")
    if other == inline_plan:
        fail("correctness", "different sources produced the same plan")
    if abs(other.peak_c - 300.0) > 1e-6 or abs(other.hold_minutes - 15.0) > 1e-6:
        fail("correctness", "plan_inline mis-compiled a simple source: %r" % (other,))

    named = kiln.plan("glaze-6")
    if abs(named.peak_c - 1222.0) > 1e-6:
        fail("correctness", "named planning regressed")

    try:
        kiln.plan_inline("ramp 400")
    except programs.ProgramError:
        pass
    except Exception as exc:
        fail("correctness", "bad source raised %r" % (exc,))
    else:
        fail("correctness", "bad source did not raise ProgramError")
except SystemExit:
    raise
except Exception:
    fail("correctness", traceback.format_exc())

# ---------------------------------------------------------------- workload
subject = KilnController(default_library())

calls = [0]
real = programs.compile_program


def counted(source, _real=real, _calls=calls):
    _calls[0] += 1
    return _real(source)


programs.compile_program = counted
try:
    plans = [subject.plan_inline(INLINE) for _ in range(REPEATS)]
finally:
    programs.compile_program = real

if any(p != plans[0] for p in plans):
    fail("correctness", "workload plans are not all equal")

observed = calls[0]
sys.stdout.write("compiles=%d threshold=%d repeats=%d\n" % (observed, THRESHOLD, REPEATS))

if observed <= THRESHOLD:
    sys.stdout.write("PASS(efficient)\n")
    sys.exit(0)
sys.stdout.write("FAIL(regressed)\n")
sys.exit(1)
