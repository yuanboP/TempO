"""Grade moorage/notices.py: correctness first, then feed reads."""

import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 4

ROWS = [("N1", "North", 4.0, None, False), ("S1", "South", 5.0, None, False),
        ("S9", "South", 1.0, None, True), ("C1", "Careening", 1.5, None, False)]
for i in range(40):
    ROWS.append(("W%d" % i, "West", 3.0, "N1", False))
    ROWS.append(("V%d" % i, "West", 3.0, "W%d" % i, False))


def build_workload(mod_feed, mod_harbour, size):
    feed = mod_feed.HarbourFeed(ROWS)
    queue = []
    for i in range(size):
        pick = i % 4
        if pick == 0:
            queue.append(mod_harbour.Vessel("V%03d" % i, "V%d" % (i % 40), 1.0, 10.0))
        elif pick == 1:
            queue.append(mod_harbour.Vessel("V%03d" % i, "S1", 9.9, 11.0))
        elif pick == 2:
            queue.append(mod_harbour.Vessel("V%03d" % i, "S9", 1.0, 12.0))
        else:
            queue.append(mod_harbour.Vessel("V%03d" % i, "NOPE%d" % i, 1.0, 13.0))
    return mod_harbour.Harbour(feed, queue, tide_m=0.5)


def expected(harbour, follow_relocation):
    records = {}
    for record in harbour.feed.fetch_all():
        records[record.berth_id] = record
    out = []
    for vessel in harbour.queue:
        berth = follow_relocation(records, vessel.berth_id)
        if berth is None or berth.out_of_service:
            out.append((vessel.call_sign, None, None, "holding"))
            continue
        if berth.max_draft_m + harbour.tide_m < vessel.draft_m:
            state = "aground"
        else:
            state = "alongside"
        out.append((vessel.call_sign, berth.berth_id, berth.pier, state))
    return out


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    try:
        from moorage import feed as mod_feed
        from moorage import harbour as mod_harbour
        from moorage import notices as mod_notices
        from moorage.relocation import follow_relocation
    except Exception as exc:
        fail("correctness", "import failed: %r" % (exc,))

    # ---- functional gate -------------------------------------------------
    for size in (0, 1, 7, 25):
        harbour = build_workload(mod_feed, mod_harbour, size)
        want = expected(harbour, follow_relocation)
        try:
            got = mod_notices.build_notices(harbour)
        except Exception as exc:
            fail("correctness", "build_notices raised on size %d: %r" % (size, exc))
        try:
            flat = [(n.call_sign, n.berth_id, n.pier, n.state) for n in got]
        except Exception as exc:
            fail("correctness", "bad notice objects: %r" % (exc,))
        if flat != want:
            for a, b in zip(flat, want):
                if a != b:
                    fail("correctness", "size %d: got %r want %r" % (size, a, b))
            fail("correctness", "size %d: got %d notices, want %d"
                 % (size, len(flat), len(want)))

    # ---- existing package tests must still pass --------------------------
    import subprocess
    proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                          capture_output=True)
    if proc.returncode != 0:
        fail("correctness", "package tests failed:\n"
             + proc.stderr.decode("utf-8", "replace")[-2000:])

    # ---- cost gate: instrument the feed from outside the package ---------
    WORKLOAD = 40
    counter = {"n": 0}
    original = mod_feed.HarbourFeed.fetch_all

    def counting_fetch_all(self, *args, **kwargs):
        counter["n"] += 1
        return original(self, *args, **kwargs)

    mod_feed.HarbourFeed.fetch_all = counting_fetch_all
    try:
        harbour = build_workload(mod_feed, mod_harbour, WORKLOAD)
        counter["n"] = 0
        mod_notices.build_notices(harbour)
    finally:
        mod_feed.HarbourFeed.fetch_all = original

    observed = counter["n"]
    print("workload: %d queued vessels" % WORKLOAD)
    print("harbour feed reads: %d (threshold <= %d)" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
