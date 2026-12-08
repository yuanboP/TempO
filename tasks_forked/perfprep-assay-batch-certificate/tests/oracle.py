"""Oracle for assay-batch-certificate. Run with python3 from the repository root."""

import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 4
WORKLOAD_SIZE = 24


def fail(kind, message):
    print("%s" % message)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


def main():
    try:
        from assaylab import certificate, rig, specimens, worksheet
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "import failed: %r" % (exc,))

    fn = getattr(certificate, "batch_certificate", None)
    if not callable(fn):
        fail("correctness", "assaylab.certificate.batch_certificate is missing")

    # ---- functional gate -------------------------------------------------
    cases = [
        specimens.synthetic_batch("GATE-A", 1),
        specimens.synthetic_batch("GATE-B", 7),
        specimens.synthetic_batch("GATE-C", 13),
        specimens.Batch(lot="GATE-EMPTY", specimens=[]),
    ]
    for batch in cases:
        try:
            got = fn(batch)
        except Exception as exc:  # noqa: BLE001
            fail("correctness", "batch_certificate(%s) raised %r" % (batch.lot, exc))
        want = certificate.envelope(batch.lot, worksheet.run_worksheet(batch))
        if got != want:
            fail("correctness", "envelope mismatch on %s:\n  got  %r\n  want %r" % (batch.lot, got, want))

    alt = rig.Calibration(lamp=1.25, balance=0.5, furnace=-0.75, house="south-bench")
    batch = specimens.synthetic_batch("GATE-CAL", 5)
    try:
        got = fn(batch, alt)
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "batch_certificate with a calibration raised %r" % (exc,))
    want = certificate.envelope(batch.lot, worksheet.run_worksheet(batch, alt))
    if got != want:
        fail("correctness", "envelope mismatch under an explicit calibration")

    # ---- cost gate -------------------------------------------------------
    counter = {"n": 0}
    original = rig.InstrumentRig.warm

    def counting_warm(self, *args, **kwargs):
        counter["n"] += 1
        return original(self, *args, **kwargs)

    rig.InstrumentRig.warm = counting_warm
    try:
        workload = specimens.synthetic_batch("AUDIT", WORKLOAD_SIZE)
        counter["n"] = 0
        result = fn(workload)
    except Exception as exc:  # noqa: BLE001
        rig.InstrumentRig.warm = original
        fail("correctness", "batch_certificate raised on the workload: %r" % (exc,))
    finally:
        rig.InstrumentRig.warm = original

    if result.get("count") != WORKLOAD_SIZE:
        fail("correctness", "workload envelope covered %r of %d specimens"
             % (result.get("count"), WORKLOAD_SIZE))

    observed = counter["n"]
    print("specimens in workload: %d" % WORKLOAD_SIZE)
    print("channel warmings observed: %d" % observed)
    print("threshold: %d" % THRESHOLD)

    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
