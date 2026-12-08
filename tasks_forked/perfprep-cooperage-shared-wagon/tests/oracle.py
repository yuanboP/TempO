#!/usr/bin/env python3
"""Grade a shared_wagon patch: correctness first, then assay_croze count."""
import os
import sys
import traceback

# repo root, not this file\'s dir: the oracle lives in /tests, the repo in /app

ROOT = os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or os.getcwd()
if os.path.isdir(os.path.join(ROOT, "cooperage")):
    sys.path.insert(0, ROOT)
else:
    sys.path.insert(0, os.getcwd())


def fail_correctness(msg):
    sys.stderr.write("correctness: {0}\n".format(msg))
    print("FAIL(correctness)")
    sys.exit(0)


def lot(tag, species="white oak", moisture=12.0, thickness=22.0, hours=40, rived=True):
    from cooperage.lots import StaveLot
    return StaveLot(tag, species, moisture, thickness, hours, rived)


def expect(cond, msg):
    if not cond:
        fail_correctness(msg)


def run_functional():
    try:
        from cooperage.yard import shared_wagon
        from cooperage.lots import StaveLot
    except Exception:
        fail_correctness("shared_wagon is missing or the package failed to import\n" + traceback.format_exc())

    a = lot("a", moisture=12.0)
    b = lot("b", species="elm")
    c = lot("c", moisture=18.0)
    d = lot("d", moisture=12.0)
    e = lot("e", species="elm")
    f = lot("f", species="ash")

    try:
        got = shared_wagon([], [a, b])
        expect(got == [], "empty morning must yield []")

        got = shared_wagon([a, b, c], [])
        expect(got == [], "empty afternoon must yield []")

        got = shared_wagon([a, b, c], [f])
        expect(got == [], "no shared croze must yield []")

        morning = [a, b, c, d]
        afternoon = [e, lot("x", moisture=18.0)]
        got = shared_wagon(morning, afternoon)
        expect([x.tag for x in got] == ["b", "c"], "partial overlap must keep morning order: {0}".format(got))

        morning = [a, d]
        afternoon = [lot("z", moisture=12.0)]
        got = shared_wagon(morning, afternoon)
        expect([x.tag for x in got] == ["a", "d"], "both morning lots of a shared cut must stay")

        morning = [a, b]
        afternoon = [lot("z", moisture=12.0), e, f]
        got = shared_wagon(morning, afternoon)
        expect([x.tag for x in got] == ["a", "b"], "full morning coverage")
        expect(all(x.tag in ("a", "b") for x in got), "afternoon lots must not appear")

        morning = [a, b]
        afternoon = [e]
        snap_m = [x.tag for x in morning]
        snap_a = [x.tag for x in afternoon]
        shared_wagon(morning, afternoon)
        expect([x.tag for x in morning] == snap_m, "must not mutate morning")
        expect([x.tag for x in afternoon] == snap_a, "must not mutate afternoon")

        # identity: returned objects are the morning lot objects
        morning = [a, b, c]
        afternoon = [e]
        got = shared_wagon(morning, afternoon)
        expect(len(got) == 1 and got[0] is b, "must return the morning lot object itself")

        # extra afternoon copies of a cut still only contribute morning lots
        morning = [c]
        afternoon = [lot("p", moisture=18.0), lot("q", moisture=18.0)]
        got = shared_wagon(morning, afternoon)
        expect([x.tag for x in got] == ["c"], "duplicate afternoon cuts still match once per morning lot")
    except SystemExit:
        raise
    except Exception:
        fail_correctness("shared_wagon raised during functional checks\n" + traceback.format_exc())


def install_probe():
    import cooperage.assay as assay
    import cooperage.book as book
    import cooperage.yard as yard

    orig = assay.assay_croze
    box = {"n": 0}

    def probe(sample):
        box["n"] += 1
        return orig(sample)

    assay.assay_croze = probe
    book.assay_croze = probe
    if hasattr(yard, "assay_croze"):
        yard.assay_croze = probe
    return box


def make_workload():
    morning = []
    afternoon = []
    # 70 morning lots, 70 afternoon lots, no shared croze.
    # Distinct species tokens keep assay keys apart so a nested walk
    # cannot break out early.
    for i in range(70):
        morning.append(lot("m{0}".format(i), species="oak{0}".format(i), moisture=10.0, thickness=20.0, hours=8))
        afternoon.append(lot("n{0}".format(i), species="elm{0}".format(i), moisture=16.0, thickness=28.0, hours=40))
    return morning, afternoon


def main():
    run_functional()

    box = install_probe()
    from cooperage.yard import shared_wagon

    morning, afternoon = make_workload()
    box["n"] = 0
    try:
        result = shared_wagon(morning, afternoon)
    except Exception:
        fail_correctness("shared_wagon raised on the workload\n" + traceback.format_exc())

    if result != []:
        fail_correctness("workload with no shared croze must yield []")

    observed = box["n"]
    threshold = 800
    print("count={0} threshold={1}".format(observed, threshold))
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
