"""Grader for foundry-mixed-schedule."""

import subprocess
import sys

THRESHOLD = 8

GRADE_CYCLE = ["GX40", "cf8m", "LM25", "gx40", "CF8M", "lm25"]


def build_tickets(MouldTicket):
    tickets = []
    for i in range(36):
        grade = GRADE_CYCLE[i % len(GRADE_CYCLE)]
        cavities = None if i % 3 == 0 else (i % 4) + 1
        tickets.append(MouldTicket(grade, "M-%03d" % (i + 1), cavities))
    return tickets


def finish(tag, extra=None):
    if extra:
        print(extra)
    print(tag)
    sys.exit(0 if tag == "PASS(efficient)" else 1)


def gate():
    run = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-q"],
        capture_output=True,
        text=True,
    )
    if run.returncode != 0:
        finish("FAIL(correctness)", "existing tests failed:\n" + run.stdout[-2000:] + run.stderr[-2000:])

    try:
        from foundry import alloys
        from foundry.floor import Foundry
        from foundry.jobs import cast_one
        from foundry.tickets import Casting, MouldTicket
    except Exception as exc:
        finish("FAIL(correctness)", "import failed: %r" % (exc,))

    if not hasattr(Foundry, "pour_schedule"):
        finish("FAIL(correctness)", "Foundry.pour_schedule is missing")

    tickets = build_tickets(MouldTicket)

    reference = Foundry("C7")
    expected = [cast_one(reference, t) for t in tickets]

    shop = Foundry("C7")
    try:
        got = list(shop.pour_schedule(tickets))
    except Exception as exc:
        finish("FAIL(correctness)", "pour_schedule raised %r" % (exc,))

    if len(got) != len(expected):
        finish("FAIL(correctness)", "expected %d castings, got %d" % (len(expected), len(got)))
    for i, (a, b) in enumerate(zip(got, expected)):
        if not isinstance(a, Casting):
            finish("FAIL(correctness)", "item %d is not a Casting: %r" % (i, a))
        if a != b:
            finish("FAIL(correctness)", "casting %d differs\n  got      %r\n  expected %r" % (i, a, b))
    if shop.log != reference.log:
        finish("FAIL(correctness)", "shift log differs from the reference log")

    if list(Foundry().pour_schedule([])) != []:
        finish("FAIL(correctness)", "an empty schedule must return an empty list")

    single = Foundry()
    one = single.pour_schedule([MouldTicket("lm25", "Z-1")])
    if len(one) != 1 or one[0].grade != "LM25" or one[0].cavities != 1:
        finish("FAIL(correctness)", "grade/cavity resolution is wrong: %r" % (one,))

    try:
        Foundry().pour_schedule([MouldTicket("ZZ99", "Z-2")])
    except alloys.UnknownGrade:
        pass
    except Exception as exc:
        finish("FAIL(correctness)", "unknown grade raised %r, expected UnknownGrade" % (exc,))
    else:
        finish("FAIL(correctness)", "unknown grade did not raise UnknownGrade")

    return MouldTicket, Foundry


def measure(MouldTicket, Foundry):
    import foundry.crucible as crucible_mod

    original = crucible_mod.Crucible.__dict__["charge"].__func__
    counter = {"n": 0}

    def counted(spec):
        counter["n"] += 1
        return original(crucible_mod.Crucible, spec)

    crucible_mod.Crucible.charge = counted
    try:
        Foundry("C7").pour_schedule(build_tickets(MouldTicket))
    finally:
        crucible_mod.Crucible.charge = classmethod(original)
    return counter["n"]


def main():
    MouldTicket, Foundry = gate()
    observed = measure(MouldTicket, Foundry)
    print("crucible charges on first schedule: %d (threshold <= %d)" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        finish("PASS(efficient)")
    finish("FAIL(regressed)")


if __name__ == "__main__":
    main()
