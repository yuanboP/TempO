"""Grader for the topping sheet."""

import sys

DAY = 140


def make_rows(n):
    rows = []
    for i in range(n):
        rows.append(
            dict(
                code="C-%03d" % i,
                vintage=2015 + (i % 6),
                litres=225 - (i % 7),
                ullage_mm=(i * 7) % 25,
                last_topped_day=DAY - ((i * 13) % 110),
                rack="rack-%d" % (i % 4),
            )
        )
    return rows


def expected_sheet(rows, day):
    """An independent reading of the specification."""
    out = []
    for row in rows:
        idle = day - row["last_topped_day"]
        if row["ullage_mm"] >= 18 or idle >= 90:
            state = "urgent"
        elif row["ullage_mm"] >= 11 or idle >= 60:
            state = "due"
        elif row["ullage_mm"] >= 6 or idle >= 30:
            state = "watch"
        else:
            state = "steady"
        if state not in ("due", "urgent"):
            continue
        out.append(
            {
                "code": row["code"],
                "rack": row["rack"],
                "state": state,
                "ullage_mm": row["ullage_mm"],
                "litres_needed": round(row["ullage_mm"] * 0.35, 2),
            }
        )
    rank = {"urgent": 0, "due": 1}
    out.sort(key=lambda e: (rank[e["state"]], -e["ullage_mm"], e["code"]))
    return out


def fail(kind, message):
    print("threshold: <= %d controller pulls" % THRESHOLD)
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


THRESHOLD = 3
WORKLOAD = 24

try:
    from barrelhouse.feed import DictController, ManifestFeed
    from barrelhouse.registry import CaskRegistry
    from barrelhouse import topping
    from barrelhouse import feed as feed_module
except Exception as exc:  # pragma: no cover
    print("import failed: %r" % (exc,))
    print("observed: n/a")
    print("threshold: <= %d controller pulls" % THRESHOLD)
    print("FAIL(correctness)")
    sys.exit(1)


def build(rows):
    return CaskRegistry(ManifestFeed(DictController(rows)))


# ---------------------------------------------------------------- correctness
cases = [make_rows(WORKLOAD), make_rows(9), [], make_rows(3)]
days = [DAY, DAY, DAY, 0]

for rows, day in zip(cases, days):
    want = expected_sheet(rows, day)
    try:
        got = topping.topping_plan(build(rows), day)
    except Exception as exc:
        print("observed: n/a")
        fail("correctness", "topping_plan raised %r on %d rows" % (exc, len(rows)))
    if not isinstance(got, list):
        print("observed: n/a")
        fail("correctness", "topping_plan returned %r, expected a list" % type(got))
    if got != want:
        print("observed: n/a")
        fail(
            "correctness",
            "sheet mismatch on %d rows\n  expected: %r\n  got:      %r" % (len(rows), want, got),
        )

# ------------------------------------------------------------------- counting
original_pull = feed_module.ManifestFeed.pull
tally = {"n": 0}


def counted_pull(self):
    tally["n"] += 1
    return original_pull(self)


feed_module.ManifestFeed.pull = counted_pull

registry = build(make_rows(WORKLOAD))
try:
    topping.topping_plan(registry, DAY)
finally:
    feed_module.ManifestFeed.pull = original_pull

observed = tally["n"]
print("workload: %d casks" % WORKLOAD)
print("observed: %d controller pulls" % observed)
print("threshold: <= %d controller pulls" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
