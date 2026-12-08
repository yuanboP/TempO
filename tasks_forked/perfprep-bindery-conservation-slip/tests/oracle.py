"""Grade a candidate conservation_slip implementation.

Run from the repository root:  python3 oracle.py
"""

import sys

sys.path.insert(0, ".")

THRESHOLD = 3


def fail(reason, detail):
    print(detail)
    print("FAIL(%s)" % reason)
    sys.exit(0)


try:
    import bindery
    from bindery import collation as C
    from bindery import reports as R
    from bindery.model import Leaf
    from bindery.model import make_gathering, make_volume
    from bindery.press import Press
except Exception as exc:  # pragma: no cover
    fail("correctness", "import failed: %r" % (exc,))

slip_fn = getattr(R, "conservation_slip", None)
if slip_fn is None:
    slip_fn = getattr(bindery, "conservation_slip", None)
if slip_fn is None:
    fail("correctness", "conservation_slip not found in bindery.reports")


def build(signature_specs, shelfmark):
    gatherings = []
    for signature, leaves in signature_specs:
        gatherings.append(make_gathering(signature, [Leaf(i, c) for i, c in leaves]))
    return make_volume(shelfmark, gatherings)


# ---- functional gate -------------------------------------------------------

small = build(
    [
        ("A", [("a1", "sound"), ("a2", "foxed"), ("a3", "sound")]),
        ("B", [("b1", "sound"), ("b2", "sound")]),
        ("C", [("c1", "torn")]),
    ],
    "MS 4",
)
expected = [
    {"signature": "A", "flagged": [{"leaf": "a2", "folio": 2, "condition": "foxed"}]},
    {"signature": "C", "flagged": [{"leaf": "c1", "folio": 6, "condition": "torn"}]},
]
try:
    got = slip_fn(Press(), small)
except Exception as exc:
    fail("correctness", "raised on a small volume: %r" % (exc,))
if got != expected:
    fail("correctness", "small volume: expected %r, got %r" % (expected, got))

clean = build([("A", [("a1", "sound"), ("a2", "sound")])], "MS 7")
try:
    got = slip_fn(Press(), clean)
except Exception as exc:
    fail("correctness", "raised on a sound volume: %r" % (exc,))
if got != []:
    fail("correctness", "sound volume: expected [], got %r" % (got,))

mixed = build(
    [
        ("A", [("a1", "wormed"), ("a2", "torn"), ("a3", "sound")]),
        ("B", [("b1", "sound")]),
        ("C", [("c1", "sound"), ("c2", "foxed")]),
    ],
    "MS 9",
)
expected = [
    {
        "signature": "A",
        "flagged": [
            {"leaf": "a1", "folio": 1, "condition": "wormed"},
            {"leaf": "a2", "folio": 2, "condition": "torn"},
        ],
    },
    {"signature": "C", "flagged": [{"leaf": "c2", "folio": 6, "condition": "foxed"}]},
]
try:
    got = slip_fn(Press(), mixed)
except Exception as exc:
    fail("correctness", "raised on a mixed volume: %r" % (exc,))
if got != expected:
    fail("correctness", "mixed volume: expected %r, got %r" % (expected, got))

# ---- instrumented workload -------------------------------------------------

calls = {"n": 0}
original = C.fold_folios


def counted(volume):
    calls["n"] += 1
    return original(volume)


C.fold_folios = counted

specs = []
for g in range(14):
    leaves = []
    for i in range(9):
        state = "foxed" if (g + i) % 2 == 0 else "sound"
        leaves.append(("g%02dl%d" % (g, i), state))
    specs.append(("S%02d" % g, leaves))
big = build(specs, "MS 100")

press = Press()
try:
    result = slip_fn(press, big)
except Exception as exc:
    C.fold_folios = original
    fail("correctness", "raised on the studio volume: %r" % (exc,))

C.fold_folios = original

reference = original(big)
want = []
for gathering in big.gatherings:
    flagged = [
        {
            "leaf": leaf.leaf_id,
            "folio": reference[leaf.leaf_id],
            "condition": leaf.condition,
        }
        for leaf in gathering.leaves
        if leaf.condition != "sound"
    ]
    if flagged:
        want.append({"signature": gathering.signature, "flagged": flagged})
if result != want:
    fail("correctness", "studio volume: %d entries expected, got %r" % (len(want), result))

observed = calls["n"]
print("volume: %d gatherings, %d leaves, %d damaged"
      % (len(big.gatherings), big.leaf_count,
         sum(len(entry["flagged"]) for entry in want)))
print("observed collation.fold_folios calls: %d" % observed)
print("threshold: <= %d" % THRESHOLD)
if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
