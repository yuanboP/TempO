#!/usr/bin/env python3
"""Grade certify_lot: correctness first, then how many ladders were stood up."""

import os
import sys
import traceback

sys.path.insert(0, os.getcwd())

THRESHOLD = 6


def fail(kind, message):
    print("reason: " + message)
    print("FAIL({0})".format(kind))
    raise SystemExit(1)


def build_lot(Sample):
    methods = ["uv", "ir", "ms"]
    lot = []
    for index in range(18):
        method = methods[index % 3]
        raw = 0.08 + 0.031 * index
        dilution = 1.0 + 0.5 * (index % 2)
        lot.append(Sample("S%02d" % index, method, round(raw, 6), dilution))
    return lot


def main():
    try:
        import assaylab
        from assaylab.bench import Bench
        from assaylab.certificates import build_row, summarize
        from assaylab.config import LabConfig, MethodLimits
        from assaylab.samples import Sample
        import assaylab.instrument as instrument
    except Exception:
        traceback.print_exc()
        fail("correctness", "package does not import")

    certify_lot = getattr(assaylab, "certify_lot", None)
    if certify_lot is None:
        fail("correctness", "assaylab.certify_lot is not exported")

    config = LabConfig(
        ladder_points=6,
        blank_offset=0.02,
        limits={
            "uv": MethodLimits(0.05, 0.5),
            "ir": MethodLimits(0.0, 0.6),
            "ms": MethodLimits(0.15, 0.8),
        },
    )
    lot = build_lot(Sample)
    handed_in = list(lot)

    calls = {"n": 0}
    original_prime = instrument.Analyzer.prime

    def counting_prime(self, *args, **kwargs):
        calls["n"] += 1
        return original_prime(self, *args, **kwargs)

    instrument.Analyzer.prime = counting_prime
    try:
        certificate = certify_lot(config, handed_in)
    except Exception:
        instrument.Analyzer.prime = original_prime
        traceback.print_exc()
        fail("correctness", "certify_lot raised on the workload")
    finally:
        instrument.Analyzer.prime = original_prime

    observed = calls["n"]

    # ---- functional gate -------------------------------------------------
    try:
        reference_bench = Bench(config)
        expected_rows = sorted(
            [build_row(s, reference_bench.run(s), config) for s in lot],
            key=lambda row: (row.method, row.sample_id),
        )
        expected = tuple(expected_rows)

        if handed_in != lot:
            fail("correctness", "the caller's list was reordered")
        if tuple(certificate.rows) != expected:
            fail("correctness", "rows do not match the reference rows/ordering")
        if certificate.summary != summarize(expected):
            fail("correctness", "summary does not match summarize() over the rows")
        if certificate.passed != all(row.flag == "in" for row in expected):
            fail("correctness", "passed does not track the row flags")

        from_generator = certify_lot(config, (s for s in lot))
        if tuple(from_generator.rows) != expected:
            fail("correctness", "a generator lot did not produce the same rows")

        empty = certify_lot(config, [])
        if tuple(empty.rows) != () or empty.summary != {} or empty.passed is not True:
            fail("correctness", "an empty lot was not certified as empty and passing")

        flagged_total = sum(b["flagged"] for b in certificate.summary.values())
        if flagged_total == 0:
            fail("correctness", "workload was expected to flag at least one row")
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail("correctness", "functional gate raised")

    # ---- efficiency ------------------------------------------------------
    print("calibration ladders stood up on the first lot: {0}".format(observed))
    print("threshold: <= {0}".format(THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
