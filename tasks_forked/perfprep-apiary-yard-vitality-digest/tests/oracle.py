"""Grade digest_yard: correctness first, then link frames on the first digest."""

import os
import subprocess
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 3
YARD_SIZE = 24


def fail(kind, note):
    print("note: %s" % note)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def make_yard(n):
    from apiary.link import DictTransport, LinkSession
    from apiary.model import Hive, Yard

    hives = []
    table = {}
    for i in range(n):
        hid = "h-%02d" % i
        hives.append(Hive(hid, 6 + (i % 7), 2021 + (i % 4)))
        table[hid] = (28.0 + (i % 13) * 0.75, 40.0 + (i % 9) * 5.0, 3.0 + (i % 11) * 2.0)
    return Yard("elm-row", hives), LinkSession(DictTransport(table))


def expected(yard, session):
    from apiary.link import GaugeRequest
    from apiary.vitality import band, vitality_score

    hives = sorted(yard.hives, key=lambda h: h.hive_id)
    readings = session.submit([GaugeRequest(h.hive_id) for h in hives])
    lookup = {r.hive_id: r for r in readings}
    entries = []
    for hive in hives:
        score = vitality_score(lookup[hive.hive_id], hive)
        entries.append({"hive_id": hive.hive_id, "score": score, "band": band(score)})
    ranked = sorted(entries, key=lambda e: (e["score"], e["hive_id"]))
    return {"yard": yard.name, "entries": entries, "weakest": ranked[0]["hive_id"] if entries else None}


def main():
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        fail("correctness", "package tests failed:\n%s" % proc.stderr[-2000:])

    try:
        import apiary.link as link_mod
        import apiary.vitality as vitality_mod
    except Exception as exc:
        fail("correctness", "import failed: %r" % exc)

    digest_yard = getattr(vitality_mod, "digest_yard", None)
    if not callable(digest_yard):
        fail("correctness", "apiary.vitality.digest_yard is missing")

    # --- functional gate -------------------------------------------------
    for size in (0, 1, 5, YARD_SIZE):
        yard, session = make_yard(size)
        want = expected(yard, session)
        try:
            got = digest_yard(session, yard)
        except Exception as exc:
            fail("correctness", "digest_yard raised on %d hives: %r" % (size, exc))
        if got != want:
            fail("correctness", "digest_yard(%d hives) returned %r, expected %r" % (size, got, want))

    # --- cost gate: frames exchanged on the first digest of a yard -------
    frames = {"n": 0}
    original = link_mod.LinkSession.submit

    def counting_submit(self, requests):
        frames["n"] += 1
        return original(self, requests)

    link_mod.LinkSession.submit = counting_submit
    try:
        yard, session = make_yard(YARD_SIZE)
        digest_yard(session, yard)
    except Exception as exc:
        link_mod.LinkSession.submit = original
        fail("correctness", "digest_yard raised while instrumented: %r" % exc)
    finally:
        link_mod.LinkSession.submit = original

    observed = frames["n"]
    print("hives in yard: %d" % YARD_SIZE)
    print("link frames on first digest: %d" % observed)
    print("threshold: %d" % THRESHOLD)
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


if __name__ == "__main__":
    main()
