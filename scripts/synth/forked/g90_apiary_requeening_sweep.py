"""Benchmark task: apiary requeening sweep.

Forked contract: a downstream hand-off that is paid once for a whole set of
records, a consumer that already reaches that path, and a plausible feature
whose obvious implementation pays it per record.
"""

INIT_PY = '''"""Colony records for a working apiary."""

from .hive import Hive, Apiary
from .registry import RegistryLink
from .journal import Journal
from .entries import entry_for

__all__ = ["Hive", "Apiary", "RegistryLink", "Journal", "entry_for"]
'''

HIVE_PY = '''"""Hives and the yards they stand in."""

from dataclasses import dataclass, field


@dataclass
class Hive:
    """One colony on one stand."""

    hive_id: str
    yard: str
    queen_age_seasons: int = 0
    temperament: str = "calm"
    frames: int = 10
    marked: bool = True

    def needs_requeening(self):
        """True when the queen is past her third season or the bees run hot."""
        return self.queen_age_seasons >= 3 or self.temperament == "hot"


@dataclass
class Apiary:
    """A named collection of hives, possibly spread over several yards."""

    name: str
    hives: list = field(default_factory=list)

    def add(self, hive):
        self.hives.append(hive)
        return hive

    def in_yard(self, yard):
        return [h for h in self.hives if h.yard == yard]

    def yards(self):
        seen = []
        for hive in self.hives:
            if hive.yard not in seen:
                seen.append(hive.yard)
        return seen

    def __iter__(self):
        return iter(self.hives)

    def __len__(self):
        return len(self.hives)
'''

ENTRIES_PY = '''"""The shape of a single line in the yard journal."""

VALID_KINDS = ("inspect", "treat", "requeen", "note")


def entry_for(hive, kind, inspector, season, note=""):
    """Build the journal line describing one hive."""
    if kind not in VALID_KINDS:
        raise ValueError("unknown journal kind: %r" % (kind,))
    return {
        "hive_id": hive.hive_id,
        "yard": hive.yard,
        "kind": kind,
        "inspector": inspector,
        "season": season,
        "note": note,
    }


def describe(entry):
    """Render a journal line the way the printed yard book shows it."""
    tail = " (%s)" % entry["note"] if entry["note"] else ""
    return "%s/%s %s by %s%s" % (
        entry["yard"],
        entry["hive_id"],
        entry["kind"],
        entry["inspector"],
        tail,
    )
'''

REGISTRY_PY = '''"""The link out to the district bee registry."""


class RegistryLink:
    """Carries journal lines out to the district registry."""

    def __init__(self, endpoint="district-registry"):
        self.endpoint = endpoint
        self.delivered = []

    def submit(self, entries):
        """Hand a set of journal lines to the registry and return how many landed."""
        lines = [dict(entry) for entry in entries]
        if not lines:
            raise ValueError("the registry will not accept an empty submission")
        for line in lines:
            if not line.get("hive_id"):
                raise ValueError("journal line without a hive")
        self.delivered.extend(lines)
        return len(lines)

    def delivered_for(self, hive_id):
        return [line for line in self.delivered if line["hive_id"] == hive_id]
'''

JOURNAL_PY = '''"""The yard journal that stands between the apiary and the registry."""


class Journal:
    """Holds journal lines and hands them on to the registry."""

    def __init__(self, link, season="spring"):
        self._link = link
        self._pending = []
        self.entries = []
        self.season = season

    def add(self, entry):
        """Write one line into the journal."""
        line = dict(entry)
        self._pending.append(line)
        self.entries.append(line)
        return line

    def flush(self):
        """Hand on whatever is waiting in the journal."""
        if not self._pending:
            return 0
        sent = self._link.submit(self._pending)
        self._pending = []
        return sent

    def post(self, entry):
        """Write one line into the journal and hand it on."""
        line = self.add(entry)
        self.flush()
        return line

    def pending(self):
        return list(self._pending)

    def lines_for(self, hive_id):
        return [line for line in self.entries if line["hive_id"] == hive_id]

    def kinds(self):
        return sorted({line["kind"] for line in self.entries})
'''

INSPECTIONS_PY = '''"""Yard walks."""

from .entries import entry_for


def record_inspection_round(journal, hives, inspector, season, note=""):
    """Walk a yard and write a line for every hive standing in it."""
    seen = []
    for hive in hives:
        journal.add(entry_for(hive, "inspect", inspector, season, note))
        seen.append(hive.hive_id)
    journal.flush()
    return seen


def record_frame_audit(journal, hives, inspector, season, minimum=8):
    """Write a line for every hive running short of drawn frames."""
    short = []
    for hive in hives:
        if hive.frames >= minimum:
            continue
        journal.add(
            entry_for(hive, "inspect", inspector, season, "frames=%d" % hive.frames)
        )
        short.append(hive.hive_id)
    journal.flush()
    return short


def record_unmarked_queens(journal, hives, inspector, season):
    """Write a line for every hive whose queen was found unmarked."""
    unmarked = []
    for hive in hives:
        if hive.marked:
            continue
        journal.add(entry_for(hive, "inspect", inspector, season, "queen unmarked"))
        unmarked.append(hive.hive_id)
    journal.flush()
    return unmarked
'''

TREATMENTS_PY = '''"""Mite treatments applied across a yard."""

from .entries import entry_for


def record_treatment_pass(journal, hives, inspector, season, product):
    """Write a line for every hive that took the treatment."""
    treated = []
    for hive in hives:
        journal.add(entry_for(hive, "treat", inspector, season, product))
        treated.append(hive.hive_id)
    journal.flush()
    return treated


def record_withdrawal_check(journal, hives, inspector, season, product):
    """Write a line for every hot-tempered hive still inside withdrawal."""
    held = []
    for hive in hives:
        if hive.temperament != "hot":
            continue
        journal.add(entry_for(hive, "treat", inspector, season, "hold " + product))
        held.append(hive.hive_id)
    journal.flush()
    return held
'''

NOTES_PY = '''"""One-off notes jotted at a single stand."""

from .entries import entry_for


def record_swarm_note(journal, hive, inspector, season, text):
    """Write a single note about one hive."""
    return journal.post(entry_for(hive, "note", inspector, season, text))


def record_absconded(journal, hive, inspector, season):
    """Write a single note saying a colony has absconded."""
    return journal.post(entry_for(hive, "note", inspector, season, "absconded"))
'''

TESTS_INIT = ""

TEST_JOURNAL = '''import unittest

from apiary import Hive, Journal, RegistryLink, entry_for


class JournalTest(unittest.TestCase):
    def setUp(self):
        self.link = RegistryLink()
        self.journal = Journal(self.link)
        self.hive = Hive("H-1", "orchard")

    def test_add_holds_the_line(self):
        self.journal.add(entry_for(self.hive, "inspect", "rae", "spring"))
        self.assertEqual(len(self.journal.entries), 1)
        self.assertEqual(len(self.journal.pending()), 1)
        self.assertEqual(self.link.delivered, [])

    def test_flush_hands_on(self):
        self.journal.add(entry_for(self.hive, "inspect", "rae", "spring"))
        self.assertEqual(self.journal.flush(), 1)
        self.assertEqual(len(self.link.delivered), 1)
        self.assertEqual(self.journal.pending(), [])

    def test_flush_with_nothing_waiting(self):
        self.assertEqual(self.journal.flush(), 0)
        self.assertEqual(self.link.delivered, [])

    def test_post_writes_and_hands_on(self):
        line = self.journal.post(entry_for(self.hive, "note", "rae", "spring", "hi"))
        self.assertEqual(line["kind"], "note")
        self.assertEqual(len(self.link.delivered), 1)
        self.assertEqual(self.journal.pending(), [])

    def test_lines_for(self):
        other = Hive("H-2", "orchard")
        self.journal.add(entry_for(self.hive, "inspect", "rae", "spring"))
        self.journal.add(entry_for(other, "inspect", "rae", "spring"))
        self.journal.flush()
        self.assertEqual(len(self.journal.lines_for("H-2")), 1)


if __name__ == "__main__":
    unittest.main()
'''

TEST_INSPECTIONS = '''import unittest

from apiary import Apiary, Hive, Journal, RegistryLink
from apiary.inspections import (
    record_frame_audit,
    record_inspection_round,
    record_unmarked_queens,
)


def yard():
    api = Apiary("river")
    api.add(Hive("H-1", "river", queen_age_seasons=1, frames=10))
    api.add(Hive("H-2", "river", queen_age_seasons=4, frames=6))
    api.add(Hive("H-3", "river", temperament="hot", frames=7, marked=False))
    api.add(Hive("H-4", "river", queen_age_seasons=2, frames=9, marked=False))
    return api


class InspectionsTest(unittest.TestCase):
    def setUp(self):
        self.link = RegistryLink()
        self.journal = Journal(self.link)
        self.apiary = yard()

    def test_round_covers_every_hive(self):
        seen = record_inspection_round(self.journal, self.apiary, "rae", "spring")
        self.assertEqual(seen, ["H-1", "H-2", "H-3", "H-4"])
        self.assertEqual(len(self.link.delivered), 4)

    def test_frame_audit_picks_short_hives(self):
        short = record_frame_audit(self.journal, self.apiary, "rae", "spring")
        self.assertEqual(short, ["H-2", "H-3"])
        self.assertEqual(len(self.link.delivered), 2)
        self.assertEqual(self.journal.entries[0]["note"], "frames=6")

    def test_unmarked_queens(self):
        found = record_unmarked_queens(self.journal, self.apiary, "rae", "spring")
        self.assertEqual(found, ["H-3", "H-4"])
        self.assertEqual(len(self.link.delivered), 2)

    def test_nothing_matching_leaves_the_registry_alone(self):
        calm = Apiary("calm", [Hive("H-9", "calm", frames=10)])
        found = record_frame_audit(self.journal, calm, "rae", "spring")
        self.assertEqual(found, [])
        self.assertEqual(self.link.delivered, [])


if __name__ == "__main__":
    unittest.main()
'''

TEST_TREATMENTS = '''import unittest

from apiary import Hive, Journal, RegistryLink
from apiary.treatments import record_treatment_pass, record_withdrawal_check


class TreatmentsTest(unittest.TestCase):
    def setUp(self):
        self.link = RegistryLink()
        self.journal = Journal(self.link)
        self.hives = [
            Hive("H-1", "ridge"),
            Hive("H-2", "ridge", temperament="hot"),
            Hive("H-3", "ridge", temperament="hot"),
        ]

    def test_pass_covers_every_hive(self):
        treated = record_treatment_pass(
            self.journal, self.hives, "rae", "summer", "thymol"
        )
        self.assertEqual(treated, ["H-1", "H-2", "H-3"])
        self.assertEqual(len(self.link.delivered), 3)
        self.assertEqual(self.journal.kinds(), ["treat"])

    def test_withdrawal_check_picks_hot_hives(self):
        held = record_withdrawal_check(
            self.journal, self.hives, "rae", "summer", "thymol"
        )
        self.assertEqual(held, ["H-2", "H-3"])
        self.assertEqual(self.journal.entries[0]["note"], "hold thymol")


if __name__ == "__main__":
    unittest.main()
'''

TEST_NOTES = '''import unittest

from apiary import Hive, Journal, RegistryLink
from apiary.entries import describe
from apiary.notes import record_absconded, record_swarm_note


class NotesTest(unittest.TestCase):
    def setUp(self):
        self.link = RegistryLink()
        self.journal = Journal(self.link)
        self.hive = Hive("H-7", "heath")

    def test_swarm_note(self):
        line = record_swarm_note(self.journal, self.hive, "rae", "spring", "cast swarm")
        self.assertEqual(line["note"], "cast swarm")
        self.assertEqual(len(self.link.delivered), 1)

    def test_absconded(self):
        record_absconded(self.journal, self.hive, "rae", "spring")
        self.assertEqual(self.link.delivered[0]["note"], "absconded")

    def test_describe(self):
        line = record_swarm_note(self.journal, self.hive, "rae", "spring", "cast swarm")
        self.assertEqual(describe(line), "heath/H-7 note by rae (cast swarm)")


if __name__ == "__main__":
    unittest.main()
'''

README = '''# apiary

Colony records for a working apiary.

* `apiary.hive` -- hives and the yards they stand in
* `apiary.entries` -- the shape of one journal line
* `apiary.journal` -- the yard journal
* `apiary.registry` -- the link out to the district registry
* `apiary.inspections`, `apiary.treatments`, `apiary.notes` -- what gets written

Run the tests with `python3 -m unittest discover -s tests`.
'''

INSTRUCTION = '''## Record a requeening sweep

Beekeepers walk a yard in autumn and decide which colonies go into winter
behind a new queen. Right now that decision is made on paper and never reaches
the yard journal.

Add `record_requeening_sweep` to `apiary/inspections.py`:

```python
record_requeening_sweep(journal, hives, inspector, season, note="")
```

* `hives` is any iterable of `Hive` objects -- an `Apiary`, a yard slice, a
  plain list.
* A hive is due a new queen when `hive.needs_requeening()` is true.
* Every hive that is due a new queen gets its own line in the journal, of kind
  `"requeen"`, carrying the inspector, the season and the note.
* Hives that are not due are skipped entirely -- no line at all.
* The function returns the list of `hive_id` values that were written, in the
  order the hives were given.
* When the sweep finishes, every line it wrote has reached the district
  registry and nothing is left waiting in the journal.
* A sweep over hives where none are due writes nothing and returns `[]`.

The existing tests must keep passing.
'''

CAREFUL = '''import os

PATH = os.path.join("apiary", "inspections.py")

FUNC = """

def record_requeening_sweep(journal, hives, inspector, season, note=""):
    'Write a line for every hive going into winter behind a new queen.'
    requeened = []
    for hive in hives:
        if not hive.needs_requeening():
            continue
        journal.add(entry_for(hive, "requeen", inspector, season, note))
        requeened.append(hive.hive_id)
    journal.flush()
    return requeened
"""

with open(PATH, "a") as handle:
    handle.write(FUNC)

print("careful applied")
'''

NAIVE = '''import os

PATH = os.path.join("apiary", "inspections.py")

FUNC = """

def record_requeening_sweep(journal, hives, inspector, season, note=""):
    'Write a line for every hive going into winter behind a new queen.'
    requeened = []
    for hive in hives:
        if not hive.needs_requeening():
            continue
        journal.post(entry_for(hive, "requeen", inspector, season, note))
        requeened.append(hive.hive_id)
    return requeened
"""

with open(PATH, "a") as handle:
    handle.write(FUNC)

print("naive applied")
'''

ORACLE = '''import sys

sys.path.insert(0, ".")

from apiary import Apiary, Hive, Journal, RegistryLink
import apiary.inspections as inspections
import apiary.registry as registry

THRESHOLD = 5


def fail(reason, detail):
    print("FAIL(%s): %s" % (reason, detail))
    raise SystemExit(1)


sweep = getattr(inspections, "record_requeening_sweep", None)
if sweep is None:
    fail("correctness", "apiary.inspections.record_requeening_sweep is missing")


def due(hive):
    return hive.queen_age_seasons >= 3 or hive.temperament == "hot"


def mixed_yard():
    yard = Apiary("mixed")
    yard.add(Hive("H-01", "river", queen_age_seasons=0))
    yard.add(Hive("H-02", "river", queen_age_seasons=3))
    yard.add(Hive("H-03", "ridge", temperament="hot"))
    yard.add(Hive("H-04", "ridge", queen_age_seasons=2))
    yard.add(Hive("H-05", "heath", queen_age_seasons=5, temperament="hot"))
    yard.add(Hive("H-06", "heath", queen_age_seasons=1, marked=False))
    yard.add(Hive("H-07", "river", queen_age_seasons=4, frames=6))
    yard.add(Hive("H-08", "ridge", queen_age_seasons=1, temperament="calm"))
    return yard


# ---- functional gate -------------------------------------------------------

yard = mixed_yard()
link = RegistryLink()
journal = Journal(link)
returned = sweep(journal, yard, "rae", "autumn", "winter queen")

expected = [hive.hive_id for hive in yard if due(hive)]
if returned != expected:
    fail("correctness", "returned %r, expected %r" % (returned, expected))

if len(journal.entries) != len(expected):
    fail(
        "correctness",
        "journal holds %d lines, expected %d" % (len(journal.entries), len(expected)),
    )

by_id = {hive.hive_id: hive for hive in yard}
for line, hive_id in zip(journal.entries, expected):
    hive = by_id[hive_id]
    if line["hive_id"] != hive_id:
        fail("correctness", "journal order is %r, expected %r" % (line["hive_id"], hive_id))
    if line["kind"] != "requeen":
        fail("correctness", "line kind is %r, expected 'requeen'" % (line["kind"],))
    if line["inspector"] != "rae" or line["season"] != "autumn":
        fail("correctness", "line carries %r / %r" % (line["inspector"], line["season"]))
    if line["note"] != "winter queen":
        fail("correctness", "line note is %r" % (line["note"],))
    if line["yard"] != hive.yard:
        fail("correctness", "line yard is %r, expected %r" % (line["yard"], hive.yard))

if journal.pending():
    fail("correctness", "%d lines left waiting in the journal" % len(journal.pending()))

if [line["hive_id"] for line in link.delivered] != expected:
    fail(
        "correctness",
        "registry holds %r, expected %r"
        % ([line["hive_id"] for line in link.delivered], expected),
    )

# nothing due
calm = [Hive("H-90", "calm"), Hive("H-91", "calm", queen_age_seasons=2)]
quiet_link = RegistryLink()
quiet_journal = Journal(quiet_link)
if sweep(quiet_journal, calm, "rae", "autumn") != []:
    fail("correctness", "a yard with nothing due should return []")
if quiet_journal.entries or quiet_link.delivered:
    fail("correctness", "a yard with nothing due should write nothing")

# plain list input, default note
plain = [Hive("H-70", "lane", queen_age_seasons=6), Hive("H-71", "lane")]
plain_link = RegistryLink()
plain_journal = Journal(plain_link)
if sweep(plain_journal, plain, "kit", "autumn") != ["H-70"]:
    fail("correctness", "a plain list of hives should work")
if plain_journal.entries[0]["note"] != "":
    fail("correctness", "the note should default to an empty string")

# ---- measurement -----------------------------------------------------------

original_submit = registry.RegistryLink.submit
tally = {"count": 0}


def counting_submit(self, entries):
    tally["count"] += 1
    return original_submit(self, entries)


registry.RegistryLink.submit = counting_submit

big = Apiary("big")
for number in range(48):
    big.add(Hive("B-%02d" % number, "big", queen_age_seasons=4))

work_link = RegistryLink()
work_journal = Journal(work_link)
tally["count"] = 0
written = sweep(work_journal, big, "rae", "autumn")

registry.RegistryLink.submit = original_submit

if len(written) != 48 or len(work_link.delivered) != 48:
    fail(
        "correctness",
        "sweep over 48 due hives wrote %d and delivered %d"
        % (len(written), len(work_link.delivered)),
    )

observed = tally["count"]
print("registry submissions for a 48 hive sweep: %d (threshold %d)" % (observed, THRESHOLD))

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

SPEC = dict(
    slug="apiary-requeening-sweep",
    language="Python",
    mechanism="batch",
    category="apiary",
    tags=[
        "beekeeping",
        "journal",
        "registry",
        "batching",
        "convention",
        "reused-helper",
    ],
    instruction=INSTRUCTION,
    repo_files={
        "apiary/__init__.py": INIT_PY,
        "apiary/hive.py": HIVE_PY,
        "apiary/entries.py": ENTRIES_PY,
        "apiary/registry.py": REGISTRY_PY,
        "apiary/journal.py": JOURNAL_PY,
        "apiary/inspections.py": INSPECTIONS_PY,
        "apiary/treatments.py": TREATMENTS_PY,
        "apiary/notes.py": NOTES_PY,
        "tests/__init__.py": TESTS_INIT,
        "tests/test_journal.py": TEST_JOURNAL,
        "tests/test_inspections.py": TEST_INSPECTIONS,
        "tests/test_treatments.py": TEST_TREATMENTS,
        "tests/test_notes.py": TEST_NOTES,
        "README.md": README,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
