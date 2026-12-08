"""Grading script for the `certify_batch` feature.

Run from the repository root:  python3 oracle.py
"""

import subprocess
import sys

MODEL = "MX-14"
CHANNELS = ["torque", "runout", "backlash", "preload", "flatness", "humidity"]


def workload():
    readings = []
    for i in range(24):
        channel = CHANNELS[i % len(CHANNELS)]
        readings.append({"channel": channel, "value": round(1.0 + 0.37 * i, 3)})
    return readings


GATE = r'''
import sys

MODEL = "MX-14"
CHANNELS = ["torque", "runout", "backlash", "preload", "flatness", "humidity"]


def workload():
    readings = []
    for i in range(24):
        channel = CHANNELS[i % len(CHANNELS)]
        readings.append({"channel": channel, "value": round(1.0 + 0.37 * i, 3)})
    return readings


def fail(msg):
    print("GATE-FAIL: " + msg)
    sys.exit(1)


try:
    from caliper import certificates
except Exception as exc:
    fail("import failed: %r" % (exc,))

if not hasattr(certificates, "certify_batch"):
    fail("caliper.certificates.certify_batch is missing")

readings = workload()

try:
    produced = certificates.certify_batch(MODEL, readings)
except Exception as exc:
    fail("certify_batch raised %r" % (exc,))

if not isinstance(produced, list):
    fail("certify_batch returned %s, expected list" % type(produced).__name__)
if len(produced) != len(readings):
    fail("certify_batch returned %d rows for %d readings" % (len(produced), len(readings)))

for position, (got, reading) in enumerate(zip(produced, readings), 1):
    if not isinstance(got, dict):
        fail("row %d is %s, expected dict" % (position, type(got).__name__))
    expected = dict(certificates.certify_reading(MODEL, reading))
    expected["sequence"] = position
    if got != expected:
        fail("row %d is %r, expected %r" % (position, got, expected))

if certificates.certify_batch(MODEL, []) != []:
    fail("an empty run should produce an empty list")

single = certificates.certify_batch("QT-9", [{"channel": "preload", "value": 209.0}])
if len(single) != 1 or single[0]["model"] != "QT-9" or single[0]["sequence"] != 1:
    fail("single-reading run produced %r" % (single,))

try:
    certificates.certify_batch("ZZ-1", [{"channel": "torque", "value": 1.0}])
except Exception as exc:
    if type(exc).__name__ != "UnknownModel":
        fail("unknown model raised %r" % (exc,))
else:
    fail("unknown model did not raise UnknownModel")

print("GATE-OK")
'''

THRESHOLD = 2


def main():
    gate = subprocess.run(
        [sys.executable, "-c", GATE], capture_output=True, text=True
    )
    out = (gate.stdout or "").strip()
    if out:
        print(out)
    if gate.returncode != 0 or "GATE-OK" not in out:
        err = (gate.stderr or "").strip()
        if err:
            print(err[-1200:])
        print("FAIL(correctness)")
        return

    from caliper import certificates, specstore

    calls = {"n": 0}
    original = specstore.fetch_fragments

    def counted(model_id):
        calls["n"] += 1
        return original(model_id)

    specstore.fetch_fragments = counted
    try:
        readings = workload()
        certificates.certify_batch(MODEL, readings)
    finally:
        specstore.fetch_fragments = original

    print("readings in workload: %d" % len(readings))
    print("observed specstore.fetch_fragments calls: %d" % calls["n"])
    print("threshold: <= %d" % THRESHOLD)
    print("PASS(efficient)" if calls["n"] <= THRESHOLD else "FAIL(regressed)")


if __name__ == "__main__":
    main()
