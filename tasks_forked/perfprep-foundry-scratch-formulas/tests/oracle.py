"""Grade a patch that adds scratch-formula support to Refinery."""

import os
import subprocess
import sys
import traceback

sys.path.insert(0, os.getcwd())

HEATS = 40
THRESHOLD = 3

SCRATCH = (
    "# typed at the shift console\n"
    "alloy shift-trial\n"
    "part copper 84\n"
    "part tin 14\n"
    "part zinc 2\n"
    "ceiling lead 0.006\n"
    "temper 1165\n"
)

DIRTY = "alloy scrap-trial\npart copper 60\npart lead 40\nceiling lead 0.05\n"

SHELVED = "alloy shelf-stock\npart copper 90\npart tin 10\ntemper 1120\n"


def bail(detail):
    sys.stdout.write("correctness gate: %s\n" % detail)
    sys.stdout.write("FAIL(correctness)\n")
    sys.exit(1)


def gate():
    try:
        from alloykit import FormulaStore, Refinery, compile_source
        from alloykit.compiler import ChargeProgram, FormulaError
    except Exception:
        bail("package will not import\n%s" % traceback.format_exc())

    refinery = Refinery(FormulaStore({"shelf-stock": SHELVED}))

    for attr in ("program_from_source", "charge_from_source"):
        if not hasattr(refinery, attr):
            bail("Refinery has no %s" % attr)

    try:
        program = refinery.program_from_source(SCRATCH)
    except Exception:
        bail("program_from_source raised\n%s" % traceback.format_exc())

    if not isinstance(program, ChargeProgram):
        bail("program_from_source returned %r" % (program,))
    if program.name != "shift-trial":
        bail("program name is %r, expected 'shift-trial'" % (program.name,))
    if program.origin != "<scratch>":
        bail("program origin is %r, expected '<scratch>'" % (program.origin,))
    if program.temper != 1165.0:
        bail("program temper is %r, expected 1165.0" % (program.temper,))

    reference = compile_source(SCRATCH, "<scratch>")
    if program.fractions != reference.fractions:
        bail("fractions %r do not match %r" % (program.fractions, reference.fractions))
    if program.ceilings != reference.ceilings:
        bail("ceilings %r do not match %r" % (program.ceilings, reference.ceilings))

    for tonnage in (0.5, 3.0, 12.25):
        try:
            got = refinery.charge_from_source(SCRATCH, tonnage)
        except Exception:
            bail("charge_from_source raised\n%s" % traceback.format_exc())
        want = reference.charge(tonnage)
        if got != want:
            bail("charge at %g t is %r, expected %r" % (tonnage, got, want))

    dirty = refinery.program_from_source(DIRTY)
    if abs(dirty.fractions.get("lead", 0.0) - 0.05) > 1e-9:
        bail("ceiling ignored: lead settled at %r" % (dirty.fractions.get("lead"),))

    # same text, stored: the two routes must agree
    refinery.store.write("shift-trial", SCRATCH)
    if refinery.charge_from_source(SCRATCH, 4) != refinery.charge("shift-trial", 4):
        bail("scratch charge disagrees with the stored charge for the same text")

    for bad in ("part copper 1\n", "alloy x\nquench 4\n", "alloy y\n"):
        try:
            refinery.program_from_source(bad)
        except FormulaError:
            continue
        except Exception:
            bail("malformed source raised the wrong error\n%s" % traceback.format_exc())
        bail("malformed source %r was accepted" % (bad,))

    fresh = Refinery(FormulaStore({"shelf-stock": SHELVED}))
    fresh.program_from_source(SCRATCH)
    if fresh.shelved() != []:
        bail("shelved() lists %r after a scratch formula" % (fresh.shelved(),))
    fresh.program("shelf-stock")
    if fresh.shelved() != ["shelf-stock"]:
        bail("shelved() lists %r, expected ['shelf-stock']" % (fresh.shelved(),))
    fresh.purge()
    if fresh.shelved() != []:
        bail("purge() left %r on the shelf" % (fresh.shelved(),))

    result = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=os.getcwd(),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if result.returncode != 0:
        bail("existing tests fail\n%s" % result.stdout.decode("utf-8", "replace"))


def measure():
    from alloykit import FormulaStore, Refinery, solver

    tally = {"n": 0}
    settled = solver.solve_charge

    def counted(*args, **kwargs):
        tally["n"] += 1
        return settled(*args, **kwargs)

    solver.solve_charge = counted
    try:
        refinery = Refinery(FormulaStore({"shelf-stock": SHELVED}))
        for step in range(HEATS):
            refinery.charge_from_source(SCRATCH, 1.0 + 0.25 * step)
    finally:
        solver.solve_charge = settled
    return tally["n"]


def main():
    gate()
    seen = measure()
    sys.stdout.write(
        "solve_charge calls over %d scratch heats: %d (threshold <= %d)\n"
        % (HEATS, seen, THRESHOLD)
    )
    if seen <= THRESHOLD:
        sys.stdout.write("PASS(efficient)\n")
        sys.exit(0)
    sys.stdout.write("FAIL(regressed)\n")
    sys.exit(1)


main()
