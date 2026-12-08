"""Grade coil_tickets: correctness first, then schedule_lay count."""
import os
import sys
import traceback
import unittest

sys.path.insert(0, os.getcwd())

THRESHOLD = 4
WORKLOAD = 24


def verdict_correctness(detail):
    print(detail)
    print("FAIL(correctness)")
    raise SystemExit(0)


def make_spec():
    from hawser.specs import CordSpec

    return CordSpec(
        fiber="manila",
        strand_count=4,
        yarn_tex=3000,
        twist_tpm=22.0,
        diameter_mm=20.0,
        lay="S",
        tarred=False,
        target_break_kg=2400.0,
    )


def make_coil(i, fiber="manila", fill=1.0):
    from hawser.lay import schedule_lay
    from hawser.specs import Coil

    spec = make_spec()
    program = schedule_lay(spec)
    length = 50.0 + i
    mass = program.nominal_kg_per_m * length * fill
    return Coil(tag="T-%02d" % i, length_m=length, mass_kg=mass, fiber=fiber)


def functional_gate():
    from hawser.creel import Bobbin, Creel
    from hawser.job import LayJob
    from hawser.lay import apply_program, schedule_lay
    from hawser.mill import charge_bobbins, coil_tickets, set_tensioners
    from hawser.specs import FiberMismatch
    from hawser.vat import TarVat
    from hawser.mill import soak_tar

    try:
        from hawser.mill import coil_tickets as _fn
    except Exception as exc:
        verdict_correctness("coil_tickets is not importable: %s" % exc)

    spec = make_spec()
    job = LayJob(spec, bay="W1", shift="day")

    try:
        empty = coil_tickets(job, [])
    except Exception as exc:
        verdict_correctness("empty coils raised: %s" % exc)
    if empty != []:
        verdict_correctness("empty coils must return []")

    coils = [make_coil(i, fill=0.8 + 0.02 * i) for i in range(6)]
    try:
        tickets = coil_tickets(job, coils)
    except Exception as exc:
        verdict_correctness("coil_tickets raised: %s\n%s" % (exc, traceback.format_exc()))

    if not isinstance(tickets, list):
        verdict_correctness("coil_tickets must return a list")
    if len(tickets) != len(coils):
        verdict_correctness("expected %d tickets, got %d" % (len(coils), len(tickets)))

    expected = [apply_program(schedule_lay(spec), coil) for coil in coils]
    keys = ("tag", "length_m", "diameter_mm", "lay", "break_load_kg")
    for got, want, coil in zip(tickets, expected, coils):
        if not isinstance(got, dict):
            verdict_correctness("ticket is not a dict: %r" % (got,))
        for key in keys:
            if key not in got:
                verdict_correctness("ticket missing %s" % key)
        if got["tag"] != coil.tag:
            verdict_correctness("tag mismatch")
        if got["length_m"] != coil.length_m:
            verdict_correctness("length_m mismatch")
        if got["diameter_mm"] != spec.diameter_mm:
            verdict_correctness("diameter_mm mismatch")
        if got["lay"] != spec.lay:
            verdict_correctness("lay mismatch")
        if abs(got["break_load_kg"] - want["break_load_kg"]) > 1e-6:
            verdict_correctness(
                "break_load_kg got %s want %s"
                % (got["break_load_kg"], want["break_load_kg"])
            )

    bad = make_coil(99, fiber="nylon")
    try:
        coil_tickets(LayJob(spec, bay="W2", shift="swing"), [bad])
    except FiberMismatch:
        pass
    except Exception as exc:
        verdict_correctness("expected FiberMismatch, got %s" % exc)
    else:
        verdict_correctness("mismatched fiber must raise FiberMismatch")

    # Existing floor ops still behave, including sharing one bound program.
    floor = LayJob(spec, bay="W3", shift="night")
    creel = Creel(
        [Bobbin(station=i + 1, yarn_tex=spec.yarn_tex, meters=200.0) for i in range(4)]
    )
    try:
        charged = charge_bobbins(floor, creel)
        tensions = set_tensioners(floor)
        soak_tar(floor, TarVat(temp_c=20.0, level_l=1.0))
    except Exception as exc:
        verdict_correctness("existing mill ops broke: %s" % exc)
    if len(charged) != 4:
        verdict_correctness("charge_bobbins changed shape")
    if floor._program is None:
        verdict_correctness("mill ops no longer bind a program")
    if tensions["total_n"] != floor._program.tension_n:
        verdict_correctness("set_tensioners drifted from the bound program")


def measure():
    import hawser.lay as lay_mod
    from hawser.job import LayJob
    from hawser.mill import coil_tickets

    job = LayJob(make_spec(), bay="M1", shift="day")
    coils = [make_coil(i, fill=0.9) for i in range(WORKLOAD)]

    original = lay_mod.schedule_lay
    box = {"n": 0}

    def wrapped(*args, **kwargs):
        box["n"] += 1
        return original(*args, **kwargs)

    lay_mod.schedule_lay = wrapped
    try:
        # First use of the workload after instrumentation.
        out = coil_tickets(job, coils)
        if len(out) != WORKLOAD:
            verdict_correctness("workload returned %d tickets" % len(out))
    except SystemExit:
        raise
    except Exception as exc:
        verdict_correctness("workload raised: %s\n%s" % (exc, traceback.format_exc()))
    finally:
        lay_mod.schedule_lay = original
    return box["n"]


def main():
    loader = unittest.TestLoader()
    suite = loader.discover("tests")
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=0).run(suite)
    if not result.wasSuccessful():
        verdict_correctness("existing tests failed")

    try:
        from hawser.mill import coil_tickets  # noqa: F401
    except Exception as exc:
        verdict_correctness("coil_tickets missing: %s" % exc)

    functional_gate()
    observed = measure()
    print("observed=%d threshold=%d" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
