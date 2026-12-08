import sys

sys.path.insert(0, ".")

LIMIT = 6


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


try:
    from grovekeep import fixtures, plans, registry
    from grovekeep.registry import CatalogueLink
    from grovekeep.session import GroveSession
except Exception as exc:
    fail("correctness", "package does not import: %r" % (exc,))

if not hasattr(plans, "chill_profile"):
    fail("correctness", "grovekeep.plans.chill_profile is missing")

# ---------------------------------------------------------------- functional
store = fixtures.demo_store()
blocks = fixtures.demo_blocks(9)
session = GroveSession(CatalogueLink(store), blocks)

try:
    got = plans.chill_profile(session)
except Exception as exc:
    fail("correctness", "chill_profile raised: %r" % (exc,))

expected = []
for block in sorted(blocks, key=lambda b: b.block_id):
    payload = store.get(block.variety)
    expected.append(
        {
            "block": block.block_id,
            "variety": block.variety,
            "chill_hours": payload["chill_hours"] if payload else None,
        }
    )

if not isinstance(got, list):
    fail("correctness", "chill_profile returned %s, expected a list" % type(got).__name__)
if len(got) != len(expected):
    fail("correctness", "chill_profile returned %d rows, expected %d" % (len(got), len(expected)))
for index, (actual, want) in enumerate(zip(got, expected)):
    if not isinstance(actual, dict):
        fail("correctness", "row %d is %s, expected a dict" % (index, type(actual).__name__))
    for key in ("block", "variety", "chill_hours"):
        if key not in actual:
            fail("correctness", "row %d lacks key %r" % (index, key))
        if actual[key] != want[key]:
            fail(
                "correctness",
                "row %d key %r is %r, expected %r" % (index, key, actual[key], want[key]),
            )

# a second run over a session whose mirror was refreshed must agree too
session.refresh()
if plans.chill_profile(session) != expected:
    fail("correctness", "chill_profile is not stable across a refresh")

# ---------------------------------------------------------------- cost
big_blocks = fixtures.demo_blocks(60)
big_link = CatalogueLink(fixtures.demo_store())

counter = {"pulls": 0}
original = registry.CatalogueLink.pull_manifest


def counted(self):
    counter["pulls"] += 1
    return original(self)


registry.CatalogueLink.pull_manifest = counted
try:
    workload = GroveSession(big_link, big_blocks)
    rows = plans.chill_profile(workload)
finally:
    registry.CatalogueLink.pull_manifest = original

if len(rows) != 60:
    fail("correctness", "workload run returned %d rows, expected 60" % len(rows))

print("catalogue manifest pulls: %d (threshold: %d)" % (counter["pulls"], LIMIT))

if counter["pulls"] <= LIMIT:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
    raise SystemExit(1)
