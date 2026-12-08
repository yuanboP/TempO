"""Grade a `segment_totals` implementation: correctness first, then coding work."""

import os
import subprocess
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 60

RAW_VARIANTS = [
    "Yes", "yes ", "YES.",
    "No", "no.", " NO ",
    "Not sure", "not sure", "NOT SURE.",
    "Favourite", "favourite", "FAVOURITE.",
    "Don't know", "don't know", "DON'T KNOW.",
    "Later", "later", "LATER.",
]

ROWS = 900


def fail(kind, message):
    print("FAIL(%s): %s" % (kind, message))
    raise SystemExit(1)


def fields(record):
    try:
        return record.label, float(record.total), int(record.responses)
    except AttributeError:
        try:
            return record[0], float(record[1]), int(record[2])
        except Exception:
            fail("correctness", "records need label/total/responses, got %r" % (record,))


def run_existing_tests():
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-t", ".", "-s", "tests", "-p", "test_*.py"],
        cwd=os.getcwd(),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if proc.returncode != 0:
        fail("correctness", "existing tests fail:\n" + proc.stdout.decode("utf-8", "replace")[-2000:])


def main():
    run_existing_tests()

    try:
        from tallyroom import reports
        from tallyroom.codebook import Codebook
        from tallyroom.table import ResponseTable
    except Exception as exc:
        fail("correctness", "package does not import: %r" % (exc,))

    if not hasattr(reports, "segment_totals"):
        fail("correctness", "tallyroom.reports.segment_totals is missing")

    book = Codebook({"yeah": "yes", "nope": "no"})

    small = ResponseTable(
        book,
        {
            "attended": ["Yes", "no", "YES ", "Yeah", "Nope", "yes", "I think yes"],
            "spend": [10, 4, 6, 20, 1, 9, 2.5],
        },
    )
    got = [fields(r) for r in reports.segment_totals(small, "attended", "spend")]
    want = [("yes", 47.5, 5), ("no", 5.0, 2)]
    if got != want:
        fail("correctness", "expected %r, got %r" % (want, got))

    order = ResponseTable(
        book,
        {"k": ["b", "a", "b", "c", "a"], "v": [1, 2, 3, 4, 5]},
    )
    got = [fields(r) for r in reports.segment_totals(order, "k", "v")]
    want = [("b", 4.0, 2), ("a", 7.0, 2), ("c", 4.0, 1)]
    if got != want:
        fail("correctness", "first-seen ordering wrong: expected %r, got %r" % (want, got))

    empty = ResponseTable(book, {"k": [], "v": []})
    if list(reports.segment_totals(empty, "k", "v")) != []:
        fail("correctness", "an empty table must give back an empty list")

    negatives = ResponseTable(book, {"k": ["x", "X.", "y"], "v": [-1.5, 0.5, 3]})
    got = [fields(r) for r in reports.segment_totals(negatives, "k", "v")]
    want = [("x", -1.0, 2), ("y", 3.0, 1)]
    if got != want:
        fail("correctness", "expected %r, got %r" % (want, got))

    import tallyroom.normalize as normalize

    seen = {"calls": 0}
    original = normalize.canonicalize

    def counted(raw):
        seen["calls"] += 1
        return original(raw)

    normalize.canonicalize = counted
    try:
        answers = [RAW_VARIANTS[i % len(RAW_VARIANTS)] for i in range(ROWS)]
        spend = [float(i % 37) for i in range(ROWS)]
        wave = ResponseTable(book, {"answer": answers, "spend": spend})
        result = reports.segment_totals(wave, "answer", "spend")
    finally:
        normalize.canonicalize = original

    if sum(int(fields(r)[2]) for r in result) != ROWS:
        fail("correctness", "the wave report does not cover every row")

    calls = seen["calls"]
    print("canonicalize calls on first report: %d (threshold %d)" % (calls, THRESHOLD))
    if calls <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


main()
