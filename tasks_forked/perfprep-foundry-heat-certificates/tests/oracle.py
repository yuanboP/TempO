#!/usr/bin/env python3
"""Oracle for foundry-heat-certificates. Run with python3 from the repo root."""
import os
import subprocess
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 3
N_SAMPLES = 24

ELEMENTS = ("C", "Mn", "Si", "Cr", "Ni")
GRADE = {"C": (0.10, 0.30), "Mn": (0.60, 1.20), "Si": (0.10, 0.40)}


def fail(reason):
    print("FAIL(%s)" % reason)
    sys.exit(1)


def make_readings(n):
    readings = {}
    for i in range(n):
        sid = "B-%04d" % i
        readings[sid] = {
            "C": round(0.05 + (i % 7) * 0.05, 4),
            "Mn": round(0.40 + (i % 5) * 0.25, 4),
            "Si": round(0.05 + (i % 3) * 0.15, 4),
            "Cr": 0.1,
            "Ni": 0.1,
        }
    return readings


def expected_devs(channels):
    out = {}
    for element in sorted(GRADE):
        low, high = GRADE[element]
        value = float(channels.get(element, 0.0))
        if value < low:
            out[element] = round(value - low, 4)
        elif value > high:
            out[element] = round(value - high, 4)
        else:
            out[element] = 0.0
    return out


# ------------------------------------------------------------ correctness
try:
    import crucible.certificates as cert_mod
    import crucible.spectrometer as spectro_mod
    from crucible.bench import SampleBench, UnknownSample
    from crucible.heats import heat_from_ids
    from crucible.specs import SpecBook
except Exception as exc:  # pragma: no cover
    print("import error: %r" % (exc,))
    fail("correctness")

certify_heat = getattr(cert_mod, "certify_heat", None)
if not callable(certify_heat):
    print("crucible.certificates.certify_heat is missing")
    fail("correctness")

proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
    capture_output=True, text=True, cwd=os.getcwd(),
)
if proc.returncode != 0:
    print(proc.stdout[-2000:])
    print(proc.stderr[-2000:])
    print("existing package tests do not pass")
    fail("correctness")

readings = make_readings(N_SAMPLES)
spec_book = SpecBook({"A36": GRADE})

gate_ids = ["B-%04d" % i for i in (0, 3, 5, 9)]
gate_bench = SampleBench({sid: readings[sid] for sid in gate_ids})
gate_heat = heat_from_ids("H-GATE", "A36", gate_ids)
gate_spectro = spectro_mod.Spectrometer(gate_bench)

try:
    cert = certify_heat(spec_book, gate_spectro, gate_heat)
except Exception as exc:
    print("certify_heat raised on the gate heat: %r" % (exc,))
    fail("correctness")

if getattr(cert, "heat_id", None) != "H-GATE" or getattr(cert, "grade", None) != "A36":
    print("certificate header is wrong: %r / %r" % (
        getattr(cert, "heat_id", None), getattr(cert, "grade", None)))
    fail("correctness")

rows = list(getattr(cert, "rows", ()) or ())
if len(rows) != len(gate_ids):
    print("expected %d rows, got %d" % (len(gate_ids), len(rows)))
    fail("correctness")

for position, (row, sid) in enumerate(zip(rows, gate_ids)):
    want = expected_devs(readings[sid])
    if row.sample_id != sid:
        print("row %d: expected sample %s, got %s" % (position, sid, row.sample_id))
        fail("correctness")
    if row.position != position:
        print("row %d: expected position %d, got %r" % (position, position, row.position))
        fail("correctness")
    if dict(row.deviations) != want:
        print("row %s: expected %r, got %r" % (sid, want, dict(row.deviations)))
        fail("correctness")
    verdict = cert_mod.IN_SPEC if all(v == 0.0 for v in want.values()) else cert_mod.OUT_OF_SPEC
    if row.verdict != verdict:
        print("row %s: expected verdict %s, got %r" % (sid, verdict, row.verdict))
        fail("correctness")

if cert.accepted is not all(r.verdict == cert_mod.IN_SPEC for r in rows):
    print("accepted flag disagrees with the rows")
    fail("correctness")

try:
    cert_mod.render(cert)
except Exception as exc:
    print("render() failed on the produced certificate: %r" % (exc,))
    fail("correctness")

clean_ids = [sid for sid in readings if all(v == 0.0 for v in expected_devs(readings[sid]).values())]
if clean_ids:
    clean_ids = sorted(clean_ids)[:2]
    clean_bench = SampleBench({sid: readings[sid] for sid in clean_ids})
    clean_cert = certify_heat(
        spec_book, spectro_mod.Spectrometer(clean_bench),
        heat_from_ids("H-CLEAN", "A36", clean_ids))
    if not clean_cert.accepted:
        print("a heat whose samples are all inside the window was not accepted")
        fail("correctness")

empty_cert = certify_heat(
    spec_book, spectro_mod.Spectrometer(SampleBench({})),
    heat_from_ids("H-EMPTY", "A36", []))
if list(empty_cert.rows) or not empty_cert.accepted:
    print("empty heat should yield an accepted certificate with no rows")
    fail("correctness")

missing_bench = SampleBench({gate_ids[0]: readings[gate_ids[0]]})
try:
    certify_heat(spec_book, spectro_mod.Spectrometer(missing_bench),
                 heat_from_ids("H-MISS", "A36", [gate_ids[0], "B-9999"]))
except UnknownSample:
    pass
except Exception as exc:
    print("expected UnknownSample for an unseated sample, got %r" % (exc,))
    fail("correctness")
else:
    print("expected UnknownSample for an unseated sample, nothing was raised")
    fail("correctness")

# ------------------------------------------------------------ measurement
original_sweep = spectro_mod.Spectrometer.sweep
counter = {"n": 0}


def counting_sweep(self, sample_ids):
    counter["n"] += 1
    return original_sweep(self, sample_ids)


spectro_mod.Spectrometer.sweep = counting_sweep
try:
    work_ids = ["B-%04d" % i for i in range(N_SAMPLES)]
    work_bench = SampleBench(readings)
    work_heat = heat_from_ids("H-WORK", "A36", work_ids)
    work_spectro = spectro_mod.Spectrometer(work_bench)
    counter["n"] = 0
    result = certify_heat(spec_book, work_spectro, work_heat)
finally:
    spectro_mod.Spectrometer.sweep = original_sweep

if len(list(result.rows)) != N_SAMPLES:
    print("workload heat produced %d rows, expected %d" % (len(list(result.rows)), N_SAMPLES))
    fail("correctness")
for row, sid in zip(result.rows, work_ids):
    if row.sample_id != sid or dict(row.deviations) != expected_devs(readings[sid]):
        print("workload row %s is wrong" % sid)
        fail("correctness")

observed = counter["n"]
print("arc sweeps on first certification of %d samples: %d (threshold <= %d)"
      % (N_SAMPLES, observed, THRESHOLD))

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
