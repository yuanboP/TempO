"""Oracle for assay-per-interval-certification.

Run with `python3 oracle.py` from the repository root.
"""

import os
import subprocess
import sys
import unittest

THRESHOLD = 6

sys.path.insert(0, os.getcwd())


def bail(token, why):
    print(why)
    print(token)
    raise SystemExit(0 if token.startswith("PASS") else 1)


# ---------------------------------------------------------------- functional
def functional_gate():
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=os.getcwd(),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        bail("FAIL(correctness)", "existing test suite failed:\n" + proc.stdout + proc.stderr)

    from assay import fixtures
    from assay.certification import Certifier
    from assay.envelopes import canonical_method, compile_envelope
    from assay.errors import EmptyBatch
    from assay.lab import Lab
    from assay.model import Batch, Verdict

    lab = Lab(fixtures.DEPOSITS)
    certifier = Certifier(lab)

    if not hasattr(certifier, "certify_intervals"):
        bail("FAIL(correctness)", "Certifier.certify_intervals is missing")

    for batch in (fixtures.rotating_batch(), fixtures.plain_batch(),
                  fixtures.rotating_batch("B-2", "TRN", 17, 3.0, 4.0)):
        got = certifier.certify_intervals(batch)
        try:
            got = list(got)
        except TypeError:
            bail("FAIL(correctness)", "certify_intervals did not return a sequence")
        if len(got) != len(batch.intervals):
            bail("FAIL(correctness)",
                 "expected %d verdicts, got %d" % (len(batch.intervals), len(got)))
        deposit = lab.deposit(batch.deposit_id)
        for verdict, interval in zip(got, batch.intervals):
            if not isinstance(verdict, Verdict):
                bail("FAIL(correctness)", "entries must be Verdict instances")
            method = canonical_method(interval.method or batch.default_method)
            reference = compile_envelope(deposit, method)
            depth = (interval.from_m + interval.to_m) / 2.0
            want_status = ("certified"
                           if reference.accepts(depth, interval.grade_ppm)
                           else "rejected")
            want_detail = "%s @ %.2f" % (method, depth)
            if verdict.subject != interval.interval_id:
                bail("FAIL(correctness)",
                     "subject %r != %r" % (verdict.subject, interval.interval_id))
            if verdict.status != want_status:
                bail("FAIL(correctness)",
                     "%s: status %r != %r" % (interval.interval_id, verdict.status, want_status))
            if verdict.detail != want_detail:
                bail("FAIL(correctness)",
                     "%s: detail %r != %r" % (interval.interval_id, verdict.detail, want_detail))

    empty = Batch("B-empty", "MRB", "fire_assay", ())
    try:
        certifier.certify_intervals(empty)
    except EmptyBatch:
        pass
    except Exception as exc:  # noqa: BLE001
        bail("FAIL(correctness)", "empty batch raised %r, expected EmptyBatch" % (exc,))
    else:
        bail("FAIL(correctness)", "empty batch did not raise EmptyBatch")


# ------------------------------------------------------------------- counting
def measure():
    from assay import envelopes as envelopes_module
    from assay import fixtures
    from assay.certification import Certifier
    from assay.lab import Lab

    counter = {"n": 0}

    original_compile = envelopes_module.compile_envelope
    original_init = envelopes_module.Envelope.__init__

    def counting_compile(*args, **kwargs):
        counter["n"] += 1
        return original_compile(*args, **kwargs)

    seen = []

    def counting_init(self, *args, **kwargs):
        seen.append(1)
        return original_init(self, *args, **kwargs)

    envelopes_module.compile_envelope = counting_compile
    envelopes_module.Envelope.__init__ = counting_init
    try:
        lab = Lab(fixtures.DEPOSITS)
        certifier = Certifier(lab)
        batch = fixtures.rotating_batch("W-1", "MRB", 60, 0.0, 2.5)
        certifier.certify_intervals(batch)
    finally:
        envelopes_module.compile_envelope = original_compile
        envelopes_module.Envelope.__init__ = original_init

    return max(counter["n"], len(seen))


def main():
    functional_gate()
    count = measure()
    print("envelope compilations on first certify_intervals: %d" % count)
    print("threshold: %d" % THRESHOLD)
    if count <= THRESHOLD:
        print("PASS(efficient)")
        raise SystemExit(0)
    print("FAIL(regressed)")
    raise SystemExit(1)


if __name__ == "__main__":
    main()
