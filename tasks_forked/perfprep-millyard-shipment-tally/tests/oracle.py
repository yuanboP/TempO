"""Grading script for the millyard shipment tally task.

Run with ``python3 oracle.py`` from the repository root.
"""

import sys

sys.path.insert(0, ".")

BOARD_COUNT = 60


def fail(reason, detail=""):
    print("FAIL(%s)%s" % (reason, (": " + detail) if detail else ""))
    return 1


def main():
    from millyard import rules, grading
    from millyard.bands import Band, DEFAULT_BANDS
    from millyard.bench import Bench
    from millyard.inventory import make_boards

    tally = getattr(grading, "tally_shipment", None)
    if not callable(tally):
        return fail("correctness", "millyard.grading.tally_shipment is missing")

    bands = DEFAULT_BANDS
    boards = make_boards(BOARD_COUNT)

    def wanted(band_list, board_list):
        out = []
        for board in board_list:
            landed = None
            for band in band_list:
                if rules.accepts(band.rule, board):
                    landed = band.name
                    break
            out.append((board.tag, landed))
        return out

    cases = [
        (bands, boards),
        (bands, []),
        ((), boards[:5]),
        (tuple(reversed(bands)), boards[:20]),
        ((Band("only", "green and knots >= 3", 1.0),), boards[:20]),
    ]

    for band_list, board_list in cases:
        try:
            got = tally(Bench(), band_list, board_list)
        except Exception as exc:  # noqa: BLE001
            return fail("correctness", "%s: %s" % (type(exc).__name__, exc))
        try:
            got = [tuple(entry) for entry in got]
        except Exception:  # noqa: BLE001
            return fail("correctness", "result is not a list of pairs")
        expect = wanted(band_list, board_list)
        if got != expect:
            for i, (g, e) in enumerate(zip(got, expect)):
                if g != e:
                    return fail("correctness",
                                "entry %d was %r, wanted %r" % (i, g, e))
            return fail("correctness",
                        "got %d entries, wanted %d" % (len(got), len(expect)))

    # ---- cost of the first run of the workload, measured from outside ----
    built = [0]
    original = rules.Program.__init__

    def counting_init(self, *args, **kwargs):
        built[0] += 1
        return original(self, *args, **kwargs)

    rules.Program.__init__ = counting_init
    try:
        tally(Bench(), bands, boards)
    except Exception as exc:  # noqa: BLE001
        return fail("correctness", "%s: %s" % (type(exc).__name__, exc))
    finally:
        rules.Program.__init__ = original

    threshold = 3 * len(bands)
    print("programs built on first tally of %d boards across %d bands: %d"
          % (len(boards), len(bands), built[0]))
    print("threshold: <= %d" % threshold)
    if built[0] <= threshold:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
