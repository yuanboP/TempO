"""Grader: functional gate first, then one calibration count."""

import os
import subprocess
import sys

# repo root, not this file's dir: the oracle lives in /tests, the repo in /app
ROOT = (os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or os.getcwd())
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

THRESHOLD = 4
MATERIALS = ("steel", "brass", "titanium")
NUDGE = (0.0, 0.11, -0.04, 0.62, 0.02, -0.31, 0.07, -0.5)


def workload():
    from assaylab import catalog

    samples = []
    for index in range(24):
        material = MATERIALS[index % 3]
        nominal = 10.0 + index
        raw = nominal + NUDGE[index % len(NUDGE)]
        samples.append(
            catalog.Sample("sp-%02d" % index, material, nominal, raw)
        )
    return samples


def expected(samples, tolerance):
    """Reference answer built from the package's own pooled panel path."""
    from assaylab import panels, readings

    values = dict(panels.run_panel("alloy-a", samples))
    drifting = []
    worst = None
    worst_deviation = -1.0
    for sample in samples:
        spread = readings.deviation(sample, values[sample.ident])
        if spread > tolerance:
            drifting.append(sample.ident)
        if spread > worst_deviation:
            worst_deviation = spread
            worst = sample.ident
    return {"values": values, "drifting": sorted(drifting), "worst": worst}


def gate():
    from assaylab import hardware, reports

    if not hasattr(reports, "stability_report"):
        return "assaylab.reports.stability_report is missing"
    if not hasattr(reports, "coverage_report") or not hasattr(
        reports, "material_leaders"
    ):
        return "existing report functions were removed"

    samples = workload()
    for tolerance in (0.05, 0.0, 0.5):
        hardware.BENCHES.stand_down()
        want = expected(samples, tolerance)
        hardware.BENCHES.stand_down()
        got = reports.stability_report("alloy-a", samples, tolerance)
        if not isinstance(got, dict):
            return "stability_report returned %r" % (type(got).__name__,)
        if sorted(got) != ["drifting", "values", "worst"]:
            return "unexpected keys: %r" % (sorted(got),)
        if list(got["values"]) != [s.ident for s in samples]:
            return "values are not in input order at tolerance %s" % (tolerance,)
        for ident, value in want["values"].items():
            seen = got["values"].get(ident)
            if seen is None or abs(seen - value) > 1e-9:
                return "value for %s was %r, expected %r" % (ident, seen, value)
        if got["drifting"] != want["drifting"]:
            return "drifting at tolerance %s was %r, expected %r" % (
                tolerance,
                got["drifting"],
                want["drifting"],
            )
        if got["worst"] != want["worst"]:
            return "worst at tolerance %s was %r, expected %r" % (
                tolerance,
                got["worst"],
                want["worst"],
            )

    hardware.BENCHES.stand_down()
    blank = reports.stability_report("alloy-a", [])
    if blank != {"values": {}, "drifting": [], "worst": None}:
        return "empty sample list returned %r" % (blank,)

    hardware.BENCHES.stand_down()
    default = reports.stability_report("alloy-a", samples)
    if default["drifting"] != expected(samples, 0.05)["drifting"]:
        return "default tolerance is not 0.05"

    try:
        reports.stability_report("no-such-profile", samples)
    except KeyError:
        pass
    except Exception as exc:  # pragma: no cover - defensive
        return "unknown profile raised %r" % (exc,)
    else:
        return "unknown profile did not raise"

    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return "package tests failed:\n" + (proc.stdout + proc.stderr)[-1500:]
    return None


def main():
    if "--gate" in sys.argv:
        problem = gate()
        if problem:
            sys.stdout.write(problem + "\n")
            return 1
        sys.stdout.write("gate ok\n")
        return 0

    proc = subprocess.run(
        [sys.executable, os.path.abspath(__file__), "--gate"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0 or "gate ok" not in proc.stdout:
        sys.stdout.write(proc.stdout.strip()[-2000:] + "\n")
        if proc.stderr.strip():
            sys.stdout.write(proc.stderr.strip()[-2000:] + "\n")
        print("FAIL(correctness)")
        return 1

    from assaylab import hardware, reports

    counter = {"n": 0}
    original = hardware.calibrate

    def counted(profile):
        counter["n"] += 1
        return original(profile)

    hardware.calibrate = counted
    hardware.BENCHES.stand_down()

    samples = workload()
    try:
        reports.stability_report("alloy-a", samples)
    finally:
        hardware.calibrate = original

    observed = counter["n"]
    print("samples in workload: %d" % (len(samples),))
    print("bench calibrations on first report: %d (threshold <= %d)" % (
        observed,
        THRESHOLD,
    ))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
