"""Grade the tank-mate clash review."""

import itertools
import sys

sys.path.insert(0, ".")

from stocking import model, plans, taxonomy, traits  # noqa: E402

RULES = (
    ("fin-nipper", "long-finned", "nipping"),
    ("boisterous", "slow-mover", "harassment"),
    ("boisterous", "invertebrate", "predation"),
    ("fin-nipper", "invertebrate", "predation"),
    ("hard-water", "soft-water", "chemistry"),
)

GATE_PLANS = (
    ("gate-a", 200, 5000, [("tiger-barb", 8), ("betta", 1), ("cherry-shrimp", 12),
                           ("neon-tetra", 12), ("yellow-lab", 4)]),
    ("gate-b", 400, 9000, [("guppy", 6), ("puntigrus-tetrazona", 8),
                           ("trichopodus-leerii", 2), ("neritina-natalensis", 2)]),
    ("gate-c", 300, 7000, [("bronze-cory", 8), ("harlequin", 10), ("oto", 6)]),
)


def _expected_clashes(entries):
    want = set()
    for left, right in itertools.combinations(entries, 2):
        a = taxonomy.canonical_id(left[0])
        b = taxonomy.canonical_id(right[0])
        sa = traits.signature_for(a)
        sb = traits.signature_for(b)
        subject = "+".join(sorted((a, b)))
        for one, other, code in RULES:
            if (one in sa and other in sb) or (other in sa and one in sb):
                want.add(("clash", subject, code))
    return want


def _fail(reason, detail):
    print("detail: %s" % detail)
    print("FAIL(%s)" % reason)
    raise SystemExit(1)


def check_correctness():
    saw_any = False
    for name, litres, floor, rows in GATE_PLANS:
        plan = model.Plan(name, litres, floor,
                          [model.Entry(sid, n) for sid, n in rows])
        review = plans.review_plan(plan)
        got = {tuple(f) for f in review.findings if f.code == "clash"}
        want = _expected_clashes(rows)
        if got != want:
            _fail("correctness",
                  "%s clash mismatch missing=%s extra=%s"
                  % (name, sorted(want - got), sorted(got - want)))
        saw_any = saw_any or bool(want)
        for finding in review.findings:
            if not isinstance(finding, model.Finding):
                _fail("correctness", "%s returned a non-Finding" % name)
        listed = list(review.findings)
        if listed != sorted(set(listed)):
            _fail("correctness", "%s findings not sorted/deduplicated" % name)
    if not saw_any:
        _fail("correctness", "no clash findings produced by any gate plan")

    # pre-existing checks must survive
    small = model.Plan("gate-d", 180, 4500,
                       [model.Entry("neon-tetra", 3), model.Entry("bronze-cory", 8)])
    if "group-size" not in plans.review_plan(small).codes():
        _fail("correctness", "group-size check no longer fires")
    heavy = model.Plan("gate-e", 60, 99999, [model.Entry("metynnis-argenteus", 6)])
    if "bioload" not in plans.review_plan(heavy).codes():
        _fail("correctness", "bioload check no longer fires")
    clean = model.Plan("gate-f", 180, 4500,
                       [model.Entry("neon-tetra", 12), model.Entry("bronze-cory", 8)])
    if not plans.review_plan(clean).ok():
        _fail("correctness",
              "clean plan now flags %s" % (plans.review_plan(clean).findings,))


def measure():
    ids = sorted(taxonomy.SPECIES)[:40]
    plan = model.Plan("workload", 4000, 90000,
                      [model.Entry(species_id, 6) for species_id in ids])

    original = traits.expand_lineage
    counter = {"n": 0}

    def counted(clade_id):
        counter["n"] += 1
        return original(clade_id)

    traits.expand_lineage = counted
    try:
        plans.review_plan(plan)
    finally:
        traits.expand_lineage = original
    return counter["n"], 4 * len(plan.entries)


def main():
    check_correctness()
    observed, limit = measure()
    print("lineage expansions on first review: %d (limit %d)" % (observed, limit))
    if observed <= limit:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


raise SystemExit(main())
