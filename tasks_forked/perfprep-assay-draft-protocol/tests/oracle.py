"""Grader for the draft-protocol feature.

Correctness first; only a patch that behaves is measured.  The measurement wraps
the package from the outside and counts how much protocol compilation a repeated
draft workload asks for.
"""

import io
import os
import sys
import unittest

REPEATS = 14
THRESHOLD = 3

DRAFT = """
protocol bench_draft
temper 22C 25s
dose buffer 35uL
incubate 60s
read absorbance 340nm
dose diluent 20uL
incubate 40s
read absorbance 405nm
read absorbance 450nm
"""

OTHER = DRAFT.replace("dose buffer 35uL", "dose buffer 55uL")

SAMPLE = {"absorbance": 1.3, "scatter": 0.5}


def fail(reason, detail):
    print("detail: %s" % detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


def existing_tests_pass():
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir="tests", top_level_dir=".")
    runner = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0)
    outcome = runner.run(suite)
    if outcome.testsRun == 0:
        return "the package test suite did not collect"
    if not outcome.wasSuccessful():
        first = (outcome.failures + outcome.errors)[0]
        return "package tests fail: %s" % (first[0],)
    return None


def correctness():
    sys.path.insert(0, os.getcwd())
    try:
        import assaykit
        from assaykit import Bench
        from assaykit.compiler import ProtocolError
        from assaykit.library import shipped
    except Exception as exc:  # pragma: no cover - import breakage
        return "assaykit does not import: %r" % (exc,)

    broken = existing_tests_pass()
    if broken:
        return broken

    bench = Bench(shipped())

    for wanted in ("run_draft", "outline_draft"):
        if not hasattr(bench, wanted):
            return "Bench has no %s" % wanted

    # A draft behaves exactly like the same source installed under a name.
    control = Bench(shipped())
    control.install("bench_draft", DRAFT)
    expected = control.run("bench_draft", SAMPLE)
    got = bench.run_draft(DRAFT, SAMPLE)
    if got != expected:
        return "run_draft gave %r, expected %r" % (got, expected)
    if bench.outline_draft(DRAFT) != control.outline("bench_draft"):
        return "outline_draft does not match the installed outline"

    # Repeats stay stable.
    for _ in range(4):
        if bench.run_draft(DRAFT, SAMPLE) != expected:
            return "run_draft is not stable across repeated calls"

    # A different source gives a different answer.
    other = bench.run_draft(OTHER, SAMPLE)
    if other == expected:
        return "a changed draft source produced an unchanged result"
    if bench.outline_draft(OTHER) == bench.outline_draft(DRAFT):
        return "a changed draft source produced an unchanged outline"
    if bench.run_draft(DRAFT, SAMPLE) != expected:
        return "running a second draft disturbed the first"

    # Different samples still differ.
    if bench.run_draft(DRAFT, {"absorbance": 0.1}) == expected:
        return "run_draft ignores the sample"

    # Drafts are not library members.
    if "bench_draft" in bench.names():
        return "run_draft added the draft to the library"
    if bench.names() != tuple(sorted(shipped())):
        return "the library changed after running drafts"

    # Named protocols are untouched.
    if bench.run("viscosity_screen", SAMPLE) != control.run("viscosity_screen", SAMPLE):
        return "drafts disturbed an installed protocol"

    # Reinstalling still takes effect after drafts have been run.
    bench.install("viscosity_screen", DRAFT.replace("bench_draft", "viscosity_screen"))
    if bench.duration("viscosity_screen") != expected.duration:
        return "install stopped taking effect once drafts were used"

    # Bad sources still raise.
    for bad in ("protocol p\nread absorbance 340nm\n", "protocol p\ndose buffer 5uL\n"):
        try:
            bench.run_draft(bad, SAMPLE)
        except ProtocolError:
            pass
        except Exception as exc:
            return "a bad draft raised %r instead of ProtocolError" % (exc,)
        else:
            return "a bad draft did not raise"

    return None


def measure():
    import assaykit.compiler as compiler_mod
    import assaykit.tokens as tokens_mod
    from assaykit import Bench
    from assaykit.library import shipped

    tally = {"scan": 0, "compile": 0}

    real_scan = tokens_mod.tokenize
    real_compile = compiler_mod.compile_protocol

    def counted_scan(*args, **kwargs):
        tally["scan"] += 1
        return real_scan(*args, **kwargs)

    def counted_compile(*args, **kwargs):
        tally["compile"] += 1
        return real_compile(*args, **kwargs)

    tokens_mod.tokenize = counted_scan
    compiler_mod.compile_protocol = counted_compile
    try:
        bench = Bench(shipped())
        seen = []
        for _ in range(REPEATS):
            seen.append(bench.run_draft(DRAFT, SAMPLE))
    finally:
        tokens_mod.tokenize = real_scan
        compiler_mod.compile_protocol = real_compile

    if len(set(seen)) != 1:
        return None, "the workload produced inconsistent results"
    return max(tally["scan"], tally["compile"]), None


def main():
    problem = correctness()
    if problem:
        fail("correctness", problem)

    observed, problem = measure()
    if problem:
        fail("correctness", problem)

    print("workload: %d run_draft calls with one draft source" % REPEATS)
    print("observed compilations: %d" % observed)
    print("threshold: %d" % THRESHOLD)
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


if __name__ == "__main__":
    main()
