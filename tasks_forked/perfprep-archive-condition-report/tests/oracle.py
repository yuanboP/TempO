"""Grader for the condition-report feature.

Run from the repository root:  python3 oracle.py
"""

import subprocess
import sys

EMULSIONS = ("silver", "diazo", "vesicular")
COLLECTIONS = ("atlas", "beacon", "coast", "dunes")
REELS = ("R-40", "R-41", "R-42")
PER_REEL = 12
THRESHOLD = 8


def fixture_rows():
    """The raw fixture, described without touching the package."""
    rows = []
    for r, reel_id in enumerate(REELS):
        for i in range(PER_REEL):
            n = r * PER_REEL + i
            rows.append(
                {
                    "ref": "%s-%02d" % (reel_id, i),
                    "reel": reel_id,
                    "offset": 10 * (i + 1),
                    "density": round(0.28 + 0.06 * (n % 11), 2),
                    "emulsion": EMULSIONS[n % 3],
                    "collection": COLLECTIONS[n % 4],
                    "accession": "1998-%02d" % (1 + (n % 3),),
                }
            )
    return rows


def build_catalog():
    import stacks

    media = stacks.MediaStore()
    records = []
    for reel_id in REELS:
        entries = [
            {
                "offset": row["offset"],
                "density": row["density"],
                "emulsion": row["emulsion"],
                "condition_note": "",
            }
            for row in fixture_rows()
            if row["reel"] == reel_id
        ]
        media.add(stacks.build_reel(reel_id, entries))
    for row in fixture_rows():
        records.append(
            stacks.Record(
                ref=row["ref"],
                reel=row["reel"],
                offset=row["offset"],
                collection=row["collection"],
                accession=row["accession"],
            )
        )
    return stacks.Catalog(media, records)


def workload():
    refs = [row["ref"] for row in fixture_rows()]
    # a worksheet as it comes off the desk: out of order, with repeats and
    # a couple of references that were never accessioned here
    order = refs[6:] + refs[:6]
    return order + ["R-40-03", "R-42-07", "Q-99-00", "R-40-99"]


def grade_of(density):
    if density >= 0.85:
        return "sound"
    if density >= 0.60:
        return "watch"
    return "fading"


def expected():
    by_ref = {row["ref"]: row for row in fixture_rows()}
    seen = []
    for ref in workload():
        if ref in by_ref and ref not in seen:
            seen.append(ref)
    rows = [
        (
            by_ref[ref]["ref"],
            by_ref[ref]["collection"],
            by_ref[ref]["emulsion"],
            round(float(by_ref[ref]["density"]), 6),
            grade_of(by_ref[ref]["density"]),
        )
        for ref in seen
    ]
    rows.sort(key=lambda row: (row[3], row[0]))
    flagged = sum(1 for row in rows if row[4] != "sound")
    collections = tuple(sorted({row[1] for row in rows}))
    return rows, flagged, collections


def actual_tuples(report):
    return [
        (
            row.ref,
            row.collection,
            row.emulsion,
            round(float(row.density), 6),
            row.grade,
        )
        for row in report.rows
    ]


def run_gate():
    import stacks.report

    catalog = build_catalog()
    report = stacks.report.condition_report(catalog, workload())

    want_rows, want_flagged, want_collections = expected()
    got_rows = actual_tuples(report)
    if got_rows != want_rows:
        print("rows mismatch")
        for want, got in zip(want_rows, got_rows):
            if want != got:
                print("  want %r" % (want,))
                print("  got  %r" % (got,))
                break
        if len(got_rows) != len(want_rows):
            print("  length want %d got %d" % (len(want_rows), len(got_rows)))
        return 1
    if int(report.flagged) != want_flagged:
        print("flagged want %d got %r" % (want_flagged, report.flagged))
        return 1
    if tuple(report.collections) != want_collections:
        print("collections want %r got %r" % (want_collections, tuple(report.collections)))
        return 1

    # an empty worksheet, and one with nothing accessioned on it
    for refs in ([], ["Q-99-00", "Q-99-01"]):
        empty = stacks.report.condition_report(catalog, refs)
        if list(empty.rows) or int(empty.flagged) != 0 or tuple(empty.collections) != ():
            print("empty worksheet not handled: %r" % (empty,))
            return 1

    # a single-reference worksheet
    one = stacks.report.condition_report(catalog, ["R-41-05"])
    if len(one.rows) != 1 or one.rows[0].ref != "R-41-05":
        print("single-reference worksheet not handled: %r" % (one,))
        return 1

    print("gate ok")
    return 0


def run_count():
    import stacks
    import stacks.access
    import stacks.digest
    import stacks.holdings
    import stacks.reader
    import stacks.report
    import stacks.spool

    original = stacks.spool.open_spool
    tally = {"n": 0}

    def counted(*args, **kwargs):
        tally["n"] += 1
        return original(*args, **kwargs)

    for name, module in list(sys.modules.items()):
        if not name.startswith("stacks"):
            continue
        if getattr(module, "open_spool", None) is original:
            setattr(module, "open_spool", counted)
    stacks.spool.open_spool = counted

    catalog = build_catalog()
    stacks.report.condition_report(catalog, workload())
    print("COUNT %d" % (tally["n"],))
    return 0


def main():
    if "--gate" in sys.argv:
        return run_gate()
    if "--count" in sys.argv:
        return run_count()

    gate = subprocess.run(
        [sys.executable, __file__, "--gate"], capture_output=True, text=True
    )
    if gate.returncode != 0:
        sys.stdout.write(gate.stdout)
        sys.stdout.write(gate.stderr)
        print("FAIL(correctness)")
        return 1

    tests = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        capture_output=True,
        text=True,
    )
    if tests.returncode != 0:
        sys.stdout.write(tests.stdout[-2000:])
        sys.stdout.write(tests.stderr[-2000:])
        print("FAIL(correctness)")
        return 1

    counted = subprocess.run(
        [sys.executable, __file__, "--count"], capture_output=True, text=True
    )
    line = [l for l in counted.stdout.splitlines() if l.startswith("COUNT ")]
    if counted.returncode != 0 or not line:
        sys.stdout.write(counted.stdout)
        sys.stdout.write(counted.stderr)
        print("FAIL(correctness)")
        return 1

    observed = int(line[0].split()[1])
    print("open_spool calls on the first worksheet: %d" % (observed,))
    print("threshold: %d" % (THRESHOLD,))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
