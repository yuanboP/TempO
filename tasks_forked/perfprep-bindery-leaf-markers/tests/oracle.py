"""Grader for bindery-leaf-markers. Run with python3 from the repo root."""

import sys

sys.path.insert(0, ".")

LEAVES = 48
THRESHOLD = 4


def fail(kind, why):
    print("reason: %s" % why)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


try:
    import bindery
    from bindery import Bindery, Gathering, Leaf
    from bindery import sealing as sealing_mod
    from bindery.sealing import blend, fold_gathering
except Exception as exc:  # noqa: BLE001
    fail("correctness", "package does not import: %r" % (exc,))


def build(gid, n):
    g = Gathering(gid=gid, revision=0)
    for i in range(n):
        g.add(Leaf(slug="%s-leaf-%03d" % (gid, i), ink=(b"%d|" % i) * 12))
    return g


def expected(g):
    seal = fold_gathering(g)
    return [(leaf.slug, blend(seal, leaf.slug)) for leaf in g.leaves]


# ---------------------------------------------------------------- correctness
bench = Bindery()

if not hasattr(bench, "leaf_markers"):
    fail("correctness", "Bindery.leaf_markers is missing")

for gid, n in (("W-01", LEAVES), ("W-02", 3), ("W-03", 1), ("W-04", 0)):
    g = build(gid, n)
    try:
        got = bench.leaf_markers(g)
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "leaf_markers(%s) raised %r" % (gid, exc))
    try:
        got = [(a, b) for a, b in got]
    except Exception:  # noqa: BLE001
        fail("correctness", "leaf_markers(%s) is not a sequence of pairs" % gid)
    want = expected(g)
    if got != want:
        fail(
            "correctness",
            "leaf_markers(%s) mismatch: got %r want %r" % (gid, got[:3], want[:3]),
        )

# markers must follow the gathering as it grows
g = build("W-05", 5)
before = bench.leaf_markers(g)
g.add(Leaf(slug="W-05-late", ink=b"late"))
after = bench.leaf_markers(g)
if after != expected(g):
    fail("correctness", "leaf_markers is stale after a leaf is added")
if len(after) != len(before) + 1:
    fail("correctness", "leaf_markers dropped the added leaf")
if [m for _, m in after[: len(before)]] == [m for _, m in before]:
    fail("correctness", "markers did not change when the gathering changed")

# other bench behaviour must survive
probe = build("W-06", 4)
if bench.docket(probe) == [] or not bench.spine_marker(probe):
    fail("correctness", "existing bench behaviour broke")

# ------------------------------------------------------------------- counting
calls = {"n": 0}
original = sealing_mod.fold_gathering


def counting_fold(gathering):
    calls["n"] += 1
    return original(gathering)


patched = 0
for name, mod in list(sys.modules.items()):
    if name != "bindery" and not name.startswith("bindery."):
        continue
    for attr in dir(mod):
        if getattr(mod, attr, None) is original:
            setattr(mod, attr, counting_fold)
            patched += 1
if patched == 0:
    fail("correctness", "could not instrument fold_gathering")

fresh_bench = Bindery("bench-audit")
workload = build("AUDIT", LEAVES)
calls["n"] = 0
result = fresh_bench.leaf_markers(workload)
observed = calls["n"]

for name, mod in list(sys.modules.items()):
    if name == "bindery" or name.startswith("bindery."):
        for attr in dir(mod):
            if getattr(mod, attr, None) is counting_fold:
                setattr(mod, attr, original)

if len(result) != LEAVES:
    fail("correctness", "workload returned %d rows, expected %d" % (len(result), LEAVES))

print("leaves in workload: %d" % LEAVES)
print("fold_gathering calls on first use: %d" % observed)
print("threshold: <= %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
    raise SystemExit(0)

print("FAIL(regressed)")
raise SystemExit(1)
