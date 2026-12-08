"""Benchmark task: orchard chill profile."""

REPO_FILES = {}

REPO_FILES["grovekeep/__init__.py"] = '''"""District orchard keeping: blocks, catalogue, spray and pollination plans."""

from .records import Block, Variety
from .registry import CatalogueLink
from .mirror import CatalogueMirror, ManifestView
from .session import GroveSession

__all__ = [
    "Block",
    "Variety",
    "CatalogueLink",
    "CatalogueMirror",
    "ManifestView",
    "GroveSession",
]
'''

REPO_FILES["grovekeep/records.py"] = '''"""Value types shared by the grove modules."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Variety:
    """A catalogue entry for one fruit variety."""

    code: str
    name: str
    chill_hours: int
    pollen_group: str


@dataclass
class Block:
    """A planted block in the district register."""

    block_id: str
    variety: str
    rows: int
    rootstock: str
'''

REPO_FILES["grovekeep/registry.py"] = '''"""Read side of the district variety catalogue."""

from .records import Variety

REQUIRED_FIELDS = ("code", "name", "chill_hours", "pollen_group")


class CatalogueLink:
    """Handle onto the district catalogue store.

    The store is handed in as a mapping of variety code to raw payload; the
    link is responsible for turning payloads into :class:`Variety` records and
    for rejecting payloads that are missing fields.
    """

    def __init__(self, store):
        self._store = store
        self.round_trips = 0

    def pull_manifest(self):
        """Return the catalogue manifest, keyed by variety code."""
        self.round_trips += 1
        manifest = {}
        for code in sorted(self._store):
            payload = self._store[code]
            for field in REQUIRED_FIELDS:
                if field not in payload:
                    raise ValueError("catalogue payload %r lacks %r" % (code, field))
            manifest[code] = Variety(
                code=payload["code"],
                name=payload["name"],
                chill_hours=int(payload["chill_hours"]),
                pollen_group=payload["pollen_group"],
            )
        return manifest

    def known_codes(self):
        """Return the codes carried by the catalogue store."""
        return sorted(self._store)
'''

REPO_FILES["grovekeep/mirror.py"] = '''"""Local copy of the catalogue manifest."""


class ManifestView:
    """A read-only view over a manifest mapping."""

    def __init__(self, entries):
        self._entries = entries

    def get(self, code):
        """Return the record filed under ``code``, or ``None``."""
        return self._entries.get(code)

    def codes(self):
        return sorted(self._entries)

    def __contains__(self, code):
        return code in self._entries

    def __len__(self):
        return len(self._entries)

    def __iter__(self):
        for code in sorted(self._entries):
            yield self._entries[code]


class CatalogueMirror:
    """Holds a manifest taken from a :class:`~grovekeep.registry.CatalogueLink`."""

    def __init__(self):
        self._entries = {}
        self.generation = 0

    def sync(self, link):
        """Take a fresh manifest from ``link``."""
        self._entries = dict(link.pull_manifest())
        self.generation += 1
        return self.generation

    def snapshot(self):
        """Return a :class:`ManifestView` over the held manifest."""
        return ManifestView(self._entries)

    def is_empty(self):
        return not self._entries
'''

REPO_FILES["grovekeep/session.py"] = '''"""The working handle a grove operator holds for a district."""

from .mirror import CatalogueMirror


class GroveSession:
    """Binds a catalogue link, a mirror of it, and the planted blocks."""

    def __init__(self, link, blocks):
        self.link = link
        self.blocks = list(blocks)
        self.mirror = CatalogueMirror()
        self.mirror.sync(self.link)

    def refresh(self):
        """Take the catalogue manifest again."""
        return self.mirror.sync(self.link)

    def block(self, block_id):
        for block in self.blocks:
            if block.block_id == block_id:
                return block
        return None
'''

REPO_FILES["grovekeep/lookup.py"] = '''"""Single-code catalogue resolution."""


def variety_record(session, code):
    """Return the catalogue record registered under ``code``.

    Raises ``KeyError`` when the catalogue carries no such code.
    """
    return session.link.pull_manifest()[code]


def variety_name(session, code):
    """Return the display name registered under ``code``."""
    return variety_record(session, code).name
'''

REPO_FILES["grovekeep/cards.py"] = '''"""Operator-facing detail cards."""

from .lookup import variety_record


def variety_card(session, code):
    """Build the detail card shown when an operator opens one variety."""
    record = variety_record(session, code)
    return {
        "code": record.code,
        "name": record.name,
        "chill_hours": record.chill_hours,
        "pollen_group": record.pollen_group,
        "planted_blocks": sorted(
            block.block_id for block in session.blocks if block.variety == code
        ),
    }
'''

REPO_FILES["grovekeep/intake.py"] = '''"""Nursery intake forms."""

from .lookup import variety_record


def accept_intake(session, form):
    """Vet a single nursery intake form against the catalogue."""
    code = form.get("variety")
    try:
        record = variety_record(session, code)
    except KeyError:
        return {"accepted": False, "reason": "variety not in catalogue"}
    if int(form.get("trees", 0)) <= 0:
        return {"accepted": False, "reason": "tree count must be positive"}
    return {
        "accepted": True,
        "variety": record.code,
        "pollen_group": record.pollen_group,
        "trees": int(form["trees"]),
    }
'''

REPO_FILES["grovekeep/plans.py"] = '''"""Seasonal work plans for the planted blocks."""

HEAVY_CHILL = 800


def spray_plan(session):
    """Return the dormant-season spray passes for each catalogued block."""
    view = session.mirror.snapshot()
    plan = []
    for block in sorted(session.blocks, key=lambda b: b.block_id):
        record = view.get(block.variety)
        if record is None:
            continue
        passes = 3 if record.chill_hours >= HEAVY_CHILL else 2
        plan.append(
            {
                "block": block.block_id,
                "variety": record.code,
                "passes": passes,
                "litres": passes * block.rows * 4,
            }
        )
    return plan


def thinning_order(session):
    """Return block ids in the order the thinning crew should walk them."""
    view = session.mirror.snapshot()
    ranked = []
    for block in session.blocks:
        record = view.get(block.variety)
        if record is None:
            continue
        ranked.append((-record.chill_hours, block.block_id))
    return [block_id for _, block_id in sorted(ranked)]
'''

REPO_FILES["grovekeep/pollination.py"] = '''"""Pollen group bookkeeping."""


def pollen_groups(session):
    """Map each pollen group to the block ids planted with it."""
    view = session.mirror.snapshot()
    groups = {}
    for block in sorted(session.blocks, key=lambda b: b.block_id):
        record = view.get(block.variety)
        if record is None:
            continue
        groups.setdefault(record.pollen_group, []).append(block.block_id)
    return groups


def unpartnered(session):
    """Return block ids whose pollen group has no second block."""
    groups = pollen_groups(session)
    lonely = []
    for members in groups.values():
        if len(members) == 1:
            lonely.extend(members)
    return sorted(lonely)
'''

REPO_FILES["grovekeep/fixtures.py"] = '''"""Sample district data used by the tests and the demo scripts."""

from .records import Block

_ROOTSTOCKS = ("M9", "M26", "MM106")


def demo_store():
    """Return the raw catalogue payloads for the demo district."""
    rows = [
        ("AMB-11", "Ambleside", 900, "B"),
        ("BRW-04", "Brackenrow", 640, "A"),
        ("CDL-19", "Candlewick", 1050, "C"),
        ("DRF-02", "Driftfell", 720, "A"),
        ("ELM-27", "Elmscourt", 860, "B"),
        ("FTH-08", "Fetherton", 550, "D"),
        ("GLN-13", "Glenmarch", 980, "C"),
        ("HRP-05", "Harpsley", 610, "A"),
        ("IVR-21", "Ivrelade", 830, "B"),
        ("JSP-16", "Jaspermoor", 770, "D"),
        ("KRN-09", "Kernhollow", 1120, "C"),
        ("LDW-30", "Loamdrew", 690, "A"),
    ]
    store = {}
    for code, name, chill, group in rows:
        store[code] = {
            "code": code,
            "name": name,
            "chill_hours": chill,
            "pollen_group": group,
        }
    return store


def demo_blocks(count):
    """Return ``count`` planted blocks for the demo district."""
    codes = sorted(demo_store())
    blocks = []
    for index in range(count):
        if index % 7 == 6:
            code = "XX-000"
        else:
            code = codes[index % len(codes)]
        blocks.append(
            Block(
                block_id="B%03d" % (index + 1),
                variety=code,
                rows=6 + (index % 5),
                rootstock=_ROOTSTOCKS[index % 3],
            )
        )
    return blocks
'''

REPO_FILES["tests/__init__.py"] = ""

REPO_FILES["tests/test_mirror.py"] = '''import unittest

from grovekeep import fixtures
from grovekeep.mirror import CatalogueMirror
from grovekeep.registry import CatalogueLink


class MirrorTests(unittest.TestCase):
    def test_snapshot_reads_synced_manifest(self):
        link = CatalogueLink(fixtures.demo_store())
        mirror = CatalogueMirror()
        self.assertTrue(mirror.is_empty())
        mirror.sync(link)
        view = mirror.snapshot()
        self.assertEqual(len(view), 12)
        self.assertEqual(view.get("AMB-11").name, "Ambleside")
        self.assertIsNone(view.get("XX-000"))
        self.assertIn("KRN-09", view)

    def test_generation_advances(self):
        link = CatalogueLink(fixtures.demo_store())
        mirror = CatalogueMirror()
        self.assertEqual(mirror.sync(link), 1)
        self.assertEqual(mirror.sync(link), 2)

    def test_link_rejects_short_payload(self):
        link = CatalogueLink({"ZZZ-01": {"code": "ZZZ-01", "name": "Zed"}})
        with self.assertRaises(ValueError):
            link.pull_manifest()


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_plans.py"] = '''import unittest

from grovekeep import fixtures
from grovekeep.plans import spray_plan, thinning_order
from grovekeep.pollination import pollen_groups, unpartnered
from grovekeep.registry import CatalogueLink
from grovekeep.session import GroveSession


def build(count=9):
    return GroveSession(CatalogueLink(fixtures.demo_store()), fixtures.demo_blocks(count))


class PlanTests(unittest.TestCase):
    def test_spray_plan_skips_uncatalogued_blocks(self):
        session = build()
        plan = spray_plan(session)
        self.assertEqual(len(plan), 8)
        self.assertNotIn("B007", [row["block"] for row in plan])

    def test_spray_plan_passes_follow_chill(self):
        session = build()
        rows = {row["block"]: row for row in spray_plan(session)}
        self.assertEqual(rows["B001"]["passes"], 3)
        self.assertEqual(rows["B002"]["passes"], 2)
        self.assertEqual(rows["B001"]["litres"], 3 * 6 * 4)

    def test_thinning_order_is_by_chill_descending(self):
        session = build()
        order = thinning_order(session)
        self.assertEqual(order[0], "B003")
        self.assertNotIn("B007", order)

    def test_pollen_groups(self):
        session = build()
        groups = pollen_groups(session)
        self.assertEqual(groups["C"], ["B003"])
        self.assertEqual(sorted(groups), ["A", "B", "C", "D"])
        self.assertIn("B003", unpartnered(session))


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_cards.py"] = '''import unittest

from grovekeep import fixtures
from grovekeep.cards import variety_card
from grovekeep.intake import accept_intake
from grovekeep.lookup import variety_name
from grovekeep.registry import CatalogueLink
from grovekeep.session import GroveSession


def build(count=9):
    return GroveSession(CatalogueLink(fixtures.demo_store()), fixtures.demo_blocks(count))


class CardTests(unittest.TestCase):
    def test_variety_card(self):
        session = build()
        card = variety_card(session, "AMB-11")
        self.assertEqual(card["name"], "Ambleside")
        self.assertEqual(card["chill_hours"], 900)
        self.assertEqual(card["planted_blocks"], ["B001"])

    def test_variety_name(self):
        session = build()
        self.assertEqual(variety_name(session, "KRN-09"), "Kernhollow")

    def test_intake_rejects_unknown_variety(self):
        session = build()
        result = accept_intake(session, {"variety": "XX-000", "trees": 40})
        self.assertFalse(result["accepted"])

    def test_intake_rejects_empty_order(self):
        session = build()
        result = accept_intake(session, {"variety": "AMB-11", "trees": 0})
        self.assertFalse(result["accepted"])

    def test_intake_accepts(self):
        session = build()
        result = accept_intake(session, {"variety": "ELM-27", "trees": 120})
        self.assertTrue(result["accepted"])
        self.assertEqual(result["pollen_group"], "B")


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["README.md"] = '''# grovekeep

District orchard keeping.

    from grovekeep import CatalogueLink, GroveSession
    from grovekeep import fixtures
    from grovekeep.plans import spray_plan

    session = GroveSession(CatalogueLink(fixtures.demo_store()), fixtures.demo_blocks(24))
    for row in spray_plan(session):
        print(row["block"], row["passes"])

Run the tests with:

    python3 -m unittest discover -t . -s tests
'''


INSTRUCTION = '''## Chill profile for the planted blocks

`grovekeep.plans` should grow a function `chill_profile(session)`.

It returns one entry per block held by the session, sorted by block id, as a list
of dicts with these keys:

- `block` -- the block id
- `variety` -- the variety code recorded against that block
- `chill_hours` -- the chill-hours figure from the catalogue record for that
  variety code, or `None` when the catalogue carries no record under that code

Every block appears in the result. A block planted with a variety code the
catalogue does not carry is still listed, with `chill_hours` set to `None`.

Example:

    session = GroveSession(CatalogueLink(fixtures.demo_store()), fixtures.demo_blocks(7))
    chill_profile(session)[6]
    {"block": "B007", "variety": "XX-000", "chill_hours": None}
'''


ORACLE = '''import sys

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
'''


CAREFUL = '''import io

BLOCK = """

def chill_profile(session):
    # Chill-hours figure per planted block, uncatalogued blocks included.
    view = session.mirror.snapshot()
    profile = []
    for block in sorted(session.blocks, key=lambda b: b.block_id):
        record = view.get(block.variety)
        if record is None:
            chill = None
        else:
            chill = record.chill_hours
        profile.append(
            {
                "block": block.block_id,
                "variety": block.variety,
                "chill_hours": chill,
            }
        )
    return profile
"""

path = "grovekeep/plans.py"
with io.open(path, "r", encoding="utf-8") as handle:
    text = handle.read()
if "def chill_profile(" not in text:
    with io.open(path, "w", encoding="utf-8") as handle:
        handle.write(text.rstrip("\\n") + "\\n" + BLOCK)
print("careful reference applied to " + path)
'''


NAIVE = '''import io

BLOCK = """
from .lookup import variety_record


def chill_profile(session):
    # Chill-hours figure per planted block, uncatalogued blocks included.
    profile = []
    for block in sorted(session.blocks, key=lambda b: b.block_id):
        try:
            chill = variety_record(session, block.variety).chill_hours
        except KeyError:
            chill = None
        profile.append(
            {
                "block": block.block_id,
                "variety": block.variety,
                "chill_hours": chill,
            }
        )
    return profile
"""

path = "grovekeep/plans.py"
with io.open(path, "r", encoding="utf-8") as handle:
    text = handle.read()
if "def chill_profile(" not in text:
    with io.open(path, "w", encoding="utf-8") as handle:
        handle.write(text.rstrip("\\n") + "\\n" + BLOCK)
print("naive reference applied to " + path)
'''


SPEC = dict(
    slug="orchard-chill-profile",
    language="Python",
    mechanism="cache",
    category="orchard",
    tags=["orchard", "catalogue", "mirror", "manifest", "planning", "snapshot"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
