
"""Oracle for perfprep-cadastre-point-owners.

Functional gate: one owner per point in order, agreeing with the package's own
single-point lookup, points outside the atlas reported as None, and the empty run.

Cost gate: extent tests, instrumented from outside. Regions nest and the atlas descends,
which is what the ownership path already relies on.
"""

import sys

THRESHOLD = 60_000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from cadastre import Atlas, Outside, Region
    import cadastre.survey as survey
    import cadastre.ownership as ownership
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(survey, "owners_at"):
    emit("FAIL(correctness)", "cadastre.survey.owners_at is not defined")

owners_at = survey.owners_at

CALLS = {"test": 0}
_original_contains = Region.contains


def _counting_contains(self, point):
    CALLS["test"] += 1
    return _original_contains(self, point)


FANOUT = 6
DEPTH = 4


def build():
    root = Region("shire", 0, FANOUT ** DEPTH, "crown")

    def grow(region, lo, hi, level):
        if level == DEPTH:
            return
        step = (hi - lo) // FANOUT
        for i in range(FANOUT):
            child = region.nest(Region(f"r{level}-{lo + i * step}",
                                       lo + i * step, lo + (i + 1) * step,
                                       f"owner-{level}-{i}"))
            grow(child, lo + i * step, lo + (i + 1) * step, level + 1)

    grow(root, 0, FANOUT ** DEPTH, 1)
    return Atlas(root)


POINTS = [(i * 7) % (FANOUT ** DEPTH) for i in range(400)] + [-1, 10 ** 6]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Region.contains = _counting_contains
CALLS["test"] = 0
owners_at(build(), POINTS)
observed = CALLS["test"]
Region.contains = _original_contains

# ---------------------------------------------------------------- functional gate
atlas = build()
expected = []
for point in POINTS:
    try:
        expected.append(ownership.owner_at(atlas, point))
    except Outside:
        expected.append(None)

try:
    got = owners_at(atlas, POINTS)
except Exception as exc:
    emit("FAIL(correctness)", f"owners_at raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "owners_at should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} owners, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"point {POINTS[i]}: expected {want!r}, got {have!r}")

if None not in expected:
    emit("FAIL(correctness)", "the workload should include points outside the atlas")

if owners_at(atlas, []) != []:
    emit("FAIL(correctness)", "an empty point list should give an empty list")

print(f"NOTE extent tests for {len(POINTS)} points over "
      f"{survey.count_regions(atlas)} regions: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
