# Oracle for loomcraft crosswalk. Run with python3 from the repo root.
import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 10


def fail(kind, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % kind)
    sys.exit(0)


try:
    from loomcraft.drafts import Draft
    from loomcraft.normalize import canonical_forms
    from loomcraft import symmetry
    from loomcraft import concordance
except Exception:
    fail("correctness", traceback.format_exc())

crosswalk = getattr(concordance, "crosswalk", None)
if crosswalk is None:
    fail("correctness", "loomcraft.concordance.crosswalk is missing")


def expected(local, archive):
    local = list(local)
    archive = list(archive)
    if not local or not archive:
        return []
    held = {}
    for draft, form in zip(archive, canonical_forms(archive)):
        held.setdefault(form, []).append(draft)
    out = []
    for draft, form in zip(local, canonical_forms(local)):
        hits = held.get(form)
        if hits:
            out.append((draft, tuple(hits)))
    return out


def shape(result):
    # normalise whatever the implementation returned into comparable names
    out = []
    for item in list(result):
        head = item[0]
        tail = item[1]
        out.append((head.name, tuple(m.name for m in tail)))
    return out


def make(name, shafts, seed, ends=10):
    threading = tuple((seed * i + i * i + seed) % shafts for i in range(ends))
    treadling = tuple((seed + i) % 4 for i in range(4))
    return Draft(name, shafts, threading, treadling)


rosepath = Draft("rosepath", 4, (0, 1, 2, 1, 0, 3), (0, 1))
birdseye = Draft("birdseye", 4, (0, 1, 2, 3, 2, 1), (0, 1))
birdseye_moved = birdseye.relabelled(1)
birdseye_again = Draft("birdseye-again", 4, (0, 1, 2, 3, 2, 1), (0, 1))
monks = Draft("monks-belt", 5, (0, 1, 2, 3, 4), ())

FIXTURES = [
    ([], []),
    ([rosepath, birdseye], []),
    ([], [birdseye]),
    ([rosepath, birdseye], [birdseye_moved, monks, birdseye_again]),
    ([birdseye, birdseye], [birdseye_moved]),
    ([rosepath], [monks]),
    ([make("l%d" % i, 4 + i % 3, i) for i in range(9)],
     [make("a%d" % i, 4 + i % 3, i // 2) for i in range(9)]),
]

for local, archive in FIXTURES:
    try:
        got = shape(crosswalk(local, archive))
    except Exception:
        fail("correctness", traceback.format_exc())
    want = shape(expected(local, archive))
    if got != want:
        fail("correctness", "on %d/%d drafts expected %r got %r" % (len(local), len(archive), want, got))

LOCAL = [make("L%d" % i, 4 + i % 3, i) for i in range(30)]
ARCHIVE = [make("A%d" % i, 4 + i % 3, i) for i in range(30)]

calls = {"n": 0}
original = symmetry.build_symmetry_atlas


def counted(width):
    calls["n"] += 1
    return original(width)


symmetry.build_symmetry_atlas = counted
try:
    result = crosswalk(LOCAL, ARCHIVE)
finally:
    symmetry.build_symmetry_atlas = original

if shape(result) != shape(expected(LOCAL, ARCHIVE)):
    fail("correctness", "workload result differs from the specified behaviour")

print("observed=%d threshold=%d" % (calls["n"], THRESHOLD))
if calls["n"] <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
