"""Grader for the annotate_log feature. Run with python3 from the repo root."""

import subprocess
import sys

THRESHOLD = 4
WORKLOAD_PROFILE = "bisque-04"
WORKLOAD_MINUTES = [0, -3, 1, 7, 12, 25, 40, 55, 70, 88, 101, 119, 133, 150,
                    166, 181, 199, 214, 230, 251, 268, 284, 301, 319, 336,
                    352, 370, 388, 405, 421, 440, 458, 477, 495, 512, 530,
                    549, 567, 586, 604, 623, 641, 660, 678, 697, 715, 734,
                    752, 771, 789, 808, 826, 845, 863, 882, 900, 919, 937,
                    5000, 12000]


def _entries():
    from kilnworks.logs import LogEntry
    return [LogEntry(minute=m, observed_c=round(18.0 + (m % 97) * 1.7, 4))
            for m in WORKLOAD_MINUTES]


def _expected(entries):
    from kilnworks.curve import build_ramp
    from kilnworks.profiles import STOCK_PROFILES, parse_profile
    table = build_ramp(parse_profile(WORKLOAD_PROFILE, STOCK_PROFILES[WORKLOAD_PROFILE]))
    out = []
    for entry in entries:
        idx = 0 if entry.minute <= 0 else min(entry.minute, len(table) - 1)
        out.append((entry.minute, entry.observed_c, table[idx],
                    round(entry.observed_c - table[idx], 4)))
    return out


def _close(a, b):
    return abs(a - b) <= 1e-6


def gate():
    """Functional check. Returns a list of problems."""
    problems = []
    try:
        from kilnworks.analysis import annotate_log
    except Exception as exc:
        return ["annotate_log is not importable from kilnworks.analysis: %r" % (exc,)]

    from kilnworks.library import CurveLibrary

    entries = _entries()
    want = _expected(entries)
    try:
        got = annotate_log(CurveLibrary(), WORKLOAD_PROFILE, entries)
    except Exception as exc:
        return ["annotate_log raised: %r" % (exc,)]

    got = list(got)
    if len(got) != len(want):
        return ["expected %d readings, got %d" % (len(want), len(got))]
    for i, (g, w) in enumerate(zip(got, want)):
        try:
            fields = (g.minute, g.observed_c, g.target_c, g.deviation_c)
        except AttributeError:
            problems.append("reading %d is missing named fields" % i)
            break
        if fields[0] != w[0] or not _close(fields[1], w[1]):
            problems.append("reading %d does not carry the log entry through" % i)
            break
        if not _close(fields[2], w[2]):
            problems.append("reading %d target %r, expected %r" % (i, fields[2], w[2]))
            break
        if not _close(fields[3], w[3]):
            problems.append("reading %d deviation %r, expected %r" % (i, fields[3], w[3]))
            break

    # empty log, and a second profile, so the answer is not hard-coded
    try:
        if list(annotate_log(CurveLibrary(), WORKLOAD_PROFILE, [])) != []:
            problems.append("an empty log should annotate to an empty list")
    except Exception as exc:
        problems.append("annotate_log raised on an empty log: %r" % (exc,))

    try:
        from kilnworks.curve import build_ramp
        from kilnworks.profiles import STOCK_PROFILES, parse_profile
        from kilnworks.logs import LogEntry
        other = "glaze-6"
        tbl = build_ramp(parse_profile(other, STOCK_PROFILES[other]))
        probe = [LogEntry(minute=m, observed_c=0.0) for m in (5, 300, 99999)]
        res = list(annotate_log(CurveLibrary(), other, probe))
        for entry, r in zip(probe, res):
            idx = min(entry.minute, len(tbl) - 1)
            if not _close(r.target_c, tbl[idx]):
                problems.append("wrong target for profile %s at minute %d" % (other, entry.minute))
                break
    except Exception as exc:
        problems.append("annotate_log failed on a second profile: %r" % (exc,))

    return problems


def count():
    import kilnworks.curve as curve_mod

    calls = {"n": 0}
    original = curve_mod.build_ramp

    def counting_build_ramp(profile):
        calls["n"] += 1
        return original(profile)

    curve_mod.build_ramp = counting_build_ramp
    try:
        from kilnworks.analysis import annotate_log
        from kilnworks.library import CurveLibrary
        annotate_log(CurveLibrary(), WORKLOAD_PROFILE, _entries())
    finally:
        curve_mod.build_ramp = original
    print("COUNT=%d" % calls["n"])


def main():
    if "--count" in sys.argv:
        count()
        return 0

    problems = gate()
    if problems:
        for p in problems:
            print("problem:", p)
        print("FAIL(correctness)")
        return 1

    proc = subprocess.run([sys.executable, sys.argv[0], "--count"],
                          capture_output=True, text=True)
    observed = None
    for line in proc.stdout.splitlines():
        if line.startswith("COUNT="):
            observed = int(line.split("=", 1)[1])
    if observed is None:
        print(proc.stdout)
        print(proc.stderr)
        print("FAIL(correctness)")
        return 1

    print("ramp expansions during one annotate_log over %d log entries: %d"
          % (len(WORKLOAD_MINUTES), observed))
    print("threshold: %d" % THRESHOLD)
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
