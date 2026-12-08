"""Oracle for photometry-reading-flags."""

import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 4

RAWS = [
    520.0 + 54.5 * i + (i % 7) * 11.0
    for i in range(40)
]


def fail(kind, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    try:
        import bench
        from bench.profiles import profile_named
        from bench.runs import Run
        from bench.verdicts import assess
    except Exception:
        fail("correctness", traceback.format_exc())

    profile = profile_named("head-a")

    # ---- functional gate -------------------------------------------------
    try:
        run = Run(profile, RAWS)
        got = run.flags()
    except Exception:
        fail("correctness", traceback.format_exc())

    expected = []
    for raw in RAWS:
        verdict = assess(profile, raw)
        if verdict.band != "nominal":
            expected.append(verdict)

    if not isinstance(got, list):
        fail("correctness", "flags() returned %r, expected a list" % type(got))
    if len(got) != len(expected):
        fail(
            "correctness",
            "flags() returned %d entries, expected %d" % (len(got), len(expected)),
        )
    for a, b in zip(got, expected):
        for field in ("raw", "level", "band", "drift", "code"):
            if getattr(a, field, None) != getattr(b, field):
                fail(
                    "correctness",
                    "flags() entry %r disagrees with assess %r on %s" % (a, b, field),
                )

    if not expected:
        fail("correctness", "workload produced no out-of-band readings")

    # unchanged behaviour
    try:
        clean = Run(profile, [1200.0, 1210.0, 1220.0])
        if len(clean.levels()) != 3:
            fail("correctness", "levels() changed shape")
        if clean.flags() != []:
            fail("correctness", "flags() on an all-nominal run must be empty")
    except Exception:
        fail("correctness", traceback.format_exc())

    # ---- cost gate -------------------------------------------------------
    from bench import calibration

    original = calibration.build_curve
    seen = {"n": 0}

    def counted(profile_arg):
        seen["n"] += 1
        return original(profile_arg)

    for name, module in list(sys.modules.items()):
        if name == "bench" or name.startswith("bench."):
            if getattr(module, "build_curve", None) is original:
                setattr(module, "build_curve", counted)
    calibration.build_curve = counted

    subject = Run.__new__(Run)
    subject.profile = profile
    subject.readings = list(RAWS)
    subject._curve = original(profile)

    seen["n"] = 0
    try:
        subject.flags()
    except Exception:
        fail("correctness", traceback.format_exc())

    observed = seen["n"]
    print("readings: %d" % len(RAWS))
    print("observed build_curve calls: %d" % observed)
    print("threshold: %d" % THRESHOLD)

    if observed <= THRESHOLD:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


main()
