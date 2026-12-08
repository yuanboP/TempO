"""Benchmark task: apiary registry filing.

Forked contract: a round trip to an external registry is paid once for a whole
collection of records and reused by every existing filing routine; a new filing
feature reached through a one-line convenience helper pays it per record.
"""

# --------------------------------------------------------------------------
# repository
# --------------------------------------------------------------------------

INIT_PY = '''"""Bookkeeping for a beekeeping co-operative's yards, hives and lodgements."""

from .model import Harvest, Hive, Inspection, Relocation, Treatment, Yard
from .registry import Receipt, RegistryError, RegistryGateway, Transport

__all__ = [
    "Harvest",
    "Hive",
    "Inspection",
    "Relocation",
    "Treatment",
    "Yard",
    "Receipt",
    "RegistryError",
    "RegistryGateway",
    "Transport",
]
'''

MODEL_PY = '''"""The things a co-operative keeps books on."""

from dataclasses import dataclass, field


@dataclass
class Yard:
    code: str
    name: str
    parish: str
    enrolled: bool = False


@dataclass
class Hive:
    tag: str
    yard_code: str
    queen_year: int
    frames: int = 10


@dataclass
class Inspection:
    ref: str
    hive_tag: str
    looked_on: str
    brood_frames: int
    varroa_drop: int
    receipt: str = None


@dataclass
class Treatment:
    ref: str
    hive_tag: str
    applied_on: str
    substance: str
    grams: int
    receipt: str = None


@dataclass
class Harvest:
    ref: str
    hive_tag: str
    taken_on: str
    supers: int
    kilos: float
    receipt: str = None


@dataclass
class Relocation:
    ref: str
    hive_tag: str
    from_yard: str
    to_yard: str
    moved_on: str
    hauler: str = "own vehicle"
    receipt: str = None


@dataclass
class Season:
    year: int
    yards: list = field(default_factory=list)

    def yard(self, code):
        for yard in self.yards:
            if yard.code == code:
                return yard
        raise KeyError(code)
'''

REGISTRY_PY = '''"""Client for the regional apiary registry.

The registry accepts a lodgement envelope and answers with one entry per record
in it, in the order the records were given.
"""

from dataclasses import dataclass


class RegistryError(RuntimeError):
    """The registry refused an envelope."""


@dataclass(frozen=True)
class Receipt:
    reference: str
    accepted: bool


class Transport:
    """Stand-in for the registry's lodgement endpoint."""

    def __init__(self):
        self.trips = 0
        self.envelopes = []

    def post(self, envelope):
        self.trips += 1
        self.envelopes.append(envelope)
        entries = []
        for record in envelope["records"]:
            entries.append(
                {
                    "reference": "RCP-%s-%s" % (record["kind"][:3].upper(), record["ref"]),
                    "accepted": True,
                }
            )
        return {"lodgement": "LDG-%04d" % self.trips, "entries": entries}


class RegistryGateway:
    """Lodges records against one apiary's registration."""

    REQUIRED = ("kind", "ref")

    def __init__(self, transport=None, apiary_code="AP-000"):
        self.transport = transport if transport is not None else Transport()
        self.apiary_code = apiary_code

    def submit_batch(self, records):
        records = list(records)
        if not records:
            return []
        for record in records:
            for key in self.REQUIRED:
                if key not in record:
                    raise RegistryError("record is missing %r" % key)
        envelope = {"apiary": self.apiary_code, "records": records}
        reply = self.transport.post(envelope)
        entries = reply["entries"]
        if len(entries) != len(records):
            raise RegistryError("registry answered with the wrong number of entries")
        return [Receipt(entry["reference"], entry["accepted"]) for entry in entries]

    def submit_one(self, record):
        return self.submit_batch([record])[0]
'''

RECORDS_PY = '''"""Record shapes the registry understands."""


def _day(value):
    if len(value) != 10 or value[4] != "-" or value[7] != "-":
        raise ValueError("dates are written YYYY-MM-DD, got %r" % value)
    return value


def inspection_record(yard, inspection):
    return {
        "kind": "inspection",
        "ref": inspection.ref,
        "yard": yard.code,
        "parish": yard.parish,
        "hive": inspection.hive_tag,
        "on": _day(inspection.looked_on),
        "brood_frames": inspection.brood_frames,
        "varroa_drop": inspection.varroa_drop,
    }


def treatment_record(yard, treatment):
    return {
        "kind": "treatment",
        "ref": treatment.ref,
        "yard": yard.code,
        "parish": yard.parish,
        "hive": treatment.hive_tag,
        "on": _day(treatment.applied_on),
        "substance": treatment.substance,
        "grams": treatment.grams,
    }


def harvest_record(yard, harvest):
    return {
        "kind": "harvest",
        "ref": harvest.ref,
        "yard": yard.code,
        "parish": yard.parish,
        "hive": harvest.hive_tag,
        "on": _day(harvest.taken_on),
        "supers": harvest.supers,
        "kilos": round(float(harvest.kilos), 2),
    }


def relocation_record(relocation):
    return {
        "kind": "relocation",
        "ref": relocation.ref,
        "hive": relocation.hive_tag,
        "from_yard": relocation.from_yard,
        "to_yard": relocation.to_yard,
        "on": _day(relocation.moved_on),
        "hauler": relocation.hauler,
    }


def yard_record(yard):
    return {
        "kind": "yard",
        "ref": yard.code,
        "name": yard.name,
        "parish": yard.parish,
    }
'''

FILING_PY = '''"""Lodging a season's paperwork with the registry."""

from .records import harvest_record, inspection_record, treatment_record


def file_inspections(gateway, yard, inspections):
    """Lodge every inspection carried out in *yard*."""
    records = [inspection_record(yard, inspection) for inspection in inspections]
    receipts = gateway.submit_batch(records)
    for inspection, receipt in zip(inspections, receipts):
        inspection.receipt = receipt.reference
    return receipts


def file_treatments(gateway, yard, treatments):
    """Lodge every treatment applied in *yard*."""
    records = [treatment_record(yard, treatment) for treatment in treatments]
    receipts = gateway.submit_batch(records)
    for treatment, receipt in zip(treatments, receipts):
        treatment.receipt = receipt.reference
    return receipts


def file_harvests(gateway, yard, harvests):
    """Lodge every harvest taken from *yard*."""
    records = [harvest_record(yard, harvest) for harvest in harvests]
    receipts = gateway.submit_batch(records)
    for harvest, receipt in zip(harvests, receipts):
        harvest.receipt = receipt.reference
    return receipts


def outstanding(events):
    """The events in *events* that carry no receipt yet."""
    return [event for event in events if event.receipt is None]
'''

ENROLMENT_PY = '''"""Bringing a yard onto the register."""

from .records import yard_record
from .registry import RegistryError


def enrol_yard(gateway, yard):
    """Register a single yard and mark it enrolled."""
    receipt = gateway.submit_one(yard_record(yard))
    if not receipt.accepted:
        raise RegistryError("the register turned down yard %s" % yard.code)
    yard.enrolled = True
    return receipt.reference


def enrol_season(gateway, season):
    """Register every yard in *season* that is not on the register yet."""
    references = {}
    for yard in season.yards:
        if not yard.enrolled:
            references[yard.code] = enrol_yard(gateway, yard)
    return references
'''

MANIFEST_PY = '''"""The paper haulage manifest that travels with a moved hive."""

from .records import relocation_record

WIDTH = 46


def _line(label, value):
    return "%-14s %s" % (label + ":", value)


def render_manifest(relocation):
    """A single hive's movement note, as the hauler wants it."""
    record = relocation_record(relocation)
    lines = [
        "HAULAGE MANIFEST".center(WIDTH),
        "-" * WIDTH,
        _line("Movement", record["ref"]),
        _line("Hive", record["hive"]),
        _line("From yard", record["from_yard"]),
        _line("To yard", record["to_yard"]),
        _line("Moved on", record["on"]),
        _line("Hauler", record["hauler"]),
        _line("Receipt", relocation.receipt or "not lodged"),
    ]
    return "\\n".join(lines)


def render_run(relocations):
    """One sheet per hive on a haulage run."""
    return ("\\n\\n" + "=" * WIDTH + "\\n\\n").join(
        render_manifest(relocation) for relocation in relocations
    )
'''

TEST_REGISTRY_PY = '''import unittest

from apiary.records import yard_record
from apiary.registry import RegistryError, RegistryGateway, Transport
from apiary.model import Yard


class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.transport = Transport()
        self.gateway = RegistryGateway(self.transport, apiary_code="AP-217")

    def test_one_entry_per_record(self):
        records = [
            {"kind": "inspection", "ref": "I-1"},
            {"kind": "inspection", "ref": "I-2"},
        ]
        receipts = self.gateway.submit_batch(records)
        self.assertEqual(
            [receipt.reference for receipt in receipts],
            ["RCP-INS-I-1", "RCP-INS-I-2"],
        )

    def test_empty_envelope_is_not_lodged(self):
        self.assertEqual(self.gateway.submit_batch([]), [])
        self.assertEqual(self.transport.trips, 0)

    def test_apiary_code_travels_with_the_envelope(self):
        self.gateway.submit_batch([{"kind": "yard", "ref": "Y-1"}])
        self.assertEqual(self.transport.envelopes[0]["apiary"], "AP-217")

    def test_record_without_ref_is_refused(self):
        with self.assertRaises(RegistryError):
            self.gateway.submit_batch([{"kind": "yard"}])

    def test_submit_one_answers_a_single_receipt(self):
        yard = Yard("Y-9", "Long Meadow", "Ashcombe")
        receipt = self.gateway.submit_one(yard_record(yard))
        self.assertEqual(receipt.reference, "RCP-YAR-Y-9")
        self.assertTrue(receipt.accepted)


if __name__ == "__main__":
    unittest.main()
'''

TEST_FILING_PY = '''import unittest

from apiary.filing import file_harvests, file_inspections, file_treatments, outstanding
from apiary.model import Harvest, Inspection, Treatment, Yard
from apiary.registry import RegistryGateway, Transport


class FilingTests(unittest.TestCase):
    def setUp(self):
        self.transport = Transport()
        self.gateway = RegistryGateway(self.transport)
        self.yard = Yard("Y-4", "Bell Orchard", "Ashcombe", enrolled=True)

    def test_inspections_take_their_receipts(self):
        inspections = [
            Inspection("I-1", "H-1", "2025-05-04", 6, 3),
            Inspection("I-2", "H-2", "2025-05-04", 8, 1),
        ]
        file_inspections(self.gateway, self.yard, inspections)
        self.assertEqual(inspections[0].receipt, "RCP-INS-I-1")
        self.assertEqual(inspections[1].receipt, "RCP-INS-I-2")

    def test_treatment_records_carry_the_parish(self):
        treatments = [Treatment("T-1", "H-1", "2025-08-01", "oxalic", 40)]
        file_treatments(self.gateway, self.yard, treatments)
        record = self.transport.envelopes[0]["records"][0]
        self.assertEqual(record["parish"], "Ashcombe")
        self.assertEqual(record["substance"], "oxalic")

    def test_harvest_kilos_are_rounded(self):
        harvests = [Harvest("A-1", "H-3", "2025-07-19", 2, 14.3339)]
        file_harvests(self.gateway, self.yard, harvests)
        self.assertEqual(self.transport.envelopes[0]["records"][0]["kilos"], 14.33)

    def test_outstanding_skips_what_is_lodged(self):
        done = Inspection("I-9", "H-1", "2025-05-04", 6, 3, receipt="RCP-INS-I-9")
        todo = Inspection("I-10", "H-2", "2025-05-04", 6, 3)
        self.assertEqual(outstanding([done, todo]), [todo])


if __name__ == "__main__":
    unittest.main()
'''

TEST_MANIFEST_PY = '''import unittest

from apiary.enrolment import enrol_season, enrol_yard
from apiary.manifest import render_manifest, render_run
from apiary.model import Relocation, Season, Yard
from apiary.registry import RegistryGateway, Transport


class ManifestTests(unittest.TestCase):
    def test_manifest_names_both_yards(self):
        move = Relocation("M-1", "H-7", "Y-1", "Y-2", "2025-06-02")
        sheet = render_manifest(move)
        self.assertIn("Y-1", sheet)
        self.assertIn("Y-2", sheet)
        self.assertIn("not lodged", sheet)

    def test_manifest_shows_the_receipt_once_lodged(self):
        move = Relocation("M-2", "H-8", "Y-1", "Y-2", "2025-06-02", receipt="RCP-REL-M-2")
        self.assertIn("RCP-REL-M-2", render_manifest(move))

    def test_run_has_one_sheet_per_hive(self):
        moves = [
            Relocation("M-3", "H-1", "Y-1", "Y-2", "2025-06-02"),
            Relocation("M-4", "H-2", "Y-1", "Y-2", "2025-06-02"),
        ]
        self.assertEqual(render_run(moves).count("HAULAGE MANIFEST"), 2)


class EnrolmentTests(unittest.TestCase):
    def setUp(self):
        self.transport = Transport()
        self.gateway = RegistryGateway(self.transport)

    def test_enrolling_marks_the_yard(self):
        yard = Yard("Y-5", "Nine Acre", "Bexton")
        reference = enrol_yard(self.gateway, yard)
        self.assertEqual(reference, "RCP-YAR-Y-5")
        self.assertTrue(yard.enrolled)

    def test_season_skips_yards_already_on_the_register(self):
        season = Season(
            2025,
            [
                Yard("Y-6", "Withy Bed", "Bexton", enrolled=True),
                Yard("Y-7", "Cold Harbour", "Bexton"),
            ],
        )
        references = enrol_season(self.gateway, season)
        self.assertEqual(list(references), ["Y-7"])


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# apiary

Books for a beekeeping co-operative: yards, hives, the events that happen in
them, and the paperwork the regional registry wants for each one.

    apiary/model.py      the things we keep books on
    apiary/records.py    the record shapes the registry understands
    apiary/registry.py   the registry client
    apiary/filing.py     lodging a season's paperwork
    apiary/enrolment.py  bringing a yard onto the register
    apiary/manifest.py   the haulage note that travels with a moved hive

    python3 -m unittest discover -s tests -t .
'''

REPO_FILES = {
    "README.md": README_MD,
    "apiary/__init__.py": INIT_PY,
    "apiary/model.py": MODEL_PY,
    "apiary/registry.py": REGISTRY_PY,
    "apiary/records.py": RECORDS_PY,
    "apiary/filing.py": FILING_PY,
    "apiary/enrolment.py": ENROLMENT_PY,
    "apiary/manifest.py": MANIFEST_PY,
    "tests/__init__.py": "",
    "tests/test_registry.py": TEST_REGISTRY_PY,
    "tests/test_filing.py": TEST_FILING_PY,
    "tests/test_manifest.py": TEST_MANIFEST_PY,
}


# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = '''## Lodge hive relocations with the registry

Hives get moved between yards during the season. A move is a registry event like
an inspection, a treatment or a harvest, and it has to end up on the register
with a receipt against it. Right now nothing lodges relocations at all -- the
only thing we do with one is print the hauler's manifest.

Add one function to `apiary/filing.py`:

```python
def file_relocations(gateway, relocations):
    ...
```

Behaviour:

- A relocation whose `receipt` is already set has been lodged before. It is not
  sent to the registry again and it does not appear in the result.
- Every other relocation is sent to the registry as the record that
  `apiary.records.relocation_record` builds for it, and relocations reach the
  registry in the order they appear in `relocations`.
- When the registry answers, each relocation's `receipt` attribute is set to the
  `reference` of the receipt that came back for that relocation.
- The function returns a `dict` mapping the `ref` of each relocation it lodged to
  that same `reference`, in the order they were lodged.
- If there is nothing to lodge, it returns an empty dict.

`apiary/manifest.py` already prints the receipt once one is present, so a lodged
relocation's manifest should show its reference instead of `not lodged`.
'''


# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

_APPLY_HEAD = '''import io

PATH = "apiary/filing.py"
OLD_IMPORT = "from .records import harvest_record, inspection_record, treatment_record"
NEW_IMPORT = (
    "from .records import (\\n"
    "    harvest_record,\\n"
    "    inspection_record,\\n"
    "    relocation_record,\\n"
    "    treatment_record,\\n"
    ")"
)

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

assert OLD_IMPORT in source, "unexpected filing.py"
source = source.replace(OLD_IMPORT, NEW_IMPORT, 1)
'''

_APPLY_TAIL = '''
if not source.endswith("\\n"):
    source += "\\n"
source += "\\n" + FEATURE

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("patched " + PATH)
'''

CAREFUL = _APPLY_HEAD + '''
FEATURE = \'\'\'
def file_relocations(gateway, relocations):
    """Lodge every hive movement that has not been lodged yet."""
    pending = [move for move in relocations if move.receipt is None]
    records = [relocation_record(move) for move in pending]
    receipts = gateway.submit_batch(records)
    lodged = {}
    for move, receipt in zip(pending, receipts):
        move.receipt = receipt.reference
        lodged[move.ref] = receipt.reference
    return lodged
\'\'\'.lstrip("\\n")
''' + _APPLY_TAIL

NAIVE = _APPLY_HEAD + '''
FEATURE = \'\'\'
def file_relocations(gateway, relocations):
    """Lodge every hive movement that has not been lodged yet."""
    lodged = {}
    for move in relocations:
        if move.receipt is not None:
            continue
        receipt = gateway.submit_one(relocation_record(move))
        move.receipt = receipt.reference
        lodged[move.ref] = receipt.reference
    return lodged
\'\'\'.lstrip("\\n")
''' + _APPLY_TAIL


# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''"""Grader: run from the repository root with python3."""

import subprocess
import sys

THRESHOLD = 4
FLEET = 40


def fail(reason, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


# ---- functional gate -----------------------------------------------------

proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-q"],
    capture_output=True,
    text=True,
)
if proc.returncode != 0:
    fail("correctness", "existing tests fail:\n" + proc.stdout + proc.stderr)

try:
    from apiary import filing, registry
    from apiary.model import Relocation
except Exception as exc:  # pragma: no cover
    fail("correctness", "import failed: %r" % (exc,))

if not hasattr(filing, "file_relocations"):
    fail("correctness", "apiary.filing.file_relocations is missing")


def moves(count, start=1, prefix="M"):
    return [
        Relocation(
            "%s-%d" % (prefix, n),
            "H-%03d" % n,
            "Y-1",
            "Y-2",
            "2025-06-%02d" % (1 + (n % 28)),
        )
        for n in range(start, start + count)
    ]


seen = []
real_submit_batch = registry.RegistryGateway.submit_batch


def spy(self, records):
    records = list(records)
    seen.append(records)
    return real_submit_batch(self, records)


registry.RegistryGateway.submit_batch = spy

gateway = registry.RegistryGateway(registry.Transport())

# 1. plain lodgement
batch = moves(6)
lodged = filing.file_relocations(gateway, batch)
if not isinstance(lodged, dict):
    fail("correctness", "expected a dict, got %r" % (type(lodged),))
expected = {"M-%d" % n: "RCP-REL-M-%d" % n for n in range(1, 7)}
if lodged != expected:
    fail("correctness", "wrong result mapping: %r" % (lodged,))
if list(lodged) != ["M-%d" % n for n in range(1, 7)]:
    fail("correctness", "result is not in lodgement order: %r" % (list(lodged),))
for move in batch:
    if move.receipt != "RCP-REL-%s" % move.ref:
        fail("correctness", "%s carries receipt %r" % (move.ref, move.receipt))

order = [record["ref"] for records in seen for record in records]
if order != ["M-%d" % n for n in range(1, 7)]:
    fail("correctness", "relocations reached the registry out of order: %r" % (order,))
kinds = {record["kind"] for records in seen for record in records}
if kinds != {"relocation"}:
    fail("correctness", "unexpected record kinds: %r" % (kinds,))

# 2. already lodged relocations are left alone
del seen[:]
mixed = moves(4, start=20)
mixed[1].receipt = "RCP-REL-OLD"
mixed[3].receipt = "RCP-REL-OLDER"
again = filing.file_relocations(gateway, mixed)
if set(again) != {"M-20", "M-22"}:
    fail("correctness", "re-lodged something already on the register: %r" % (set(again),))
if mixed[1].receipt != "RCP-REL-OLD" or mixed[3].receipt != "RCP-REL-OLDER":
    fail("correctness", "an existing receipt was overwritten")
resent = [record["ref"] for records in seen for record in records]
if sorted(resent) != ["M-20", "M-22"]:
    fail("correctness", "wrong records sent: %r" % (resent,))

# 3. nothing to do
del seen[:]
done = moves(3, start=50)
for move in done:
    move.receipt = "RCP-REL-DONE"
if filing.file_relocations(gateway, done) != {}:
    fail("correctness", "expected an empty dict when there is nothing to lodge")

# 4. the manifest still reads correctly
from apiary.manifest import render_manifest

if "RCP-REL-M-1" not in render_manifest(batch[0]):
    fail("correctness", "manifest does not show the lodged reference")

# ---- measurement ---------------------------------------------------------

trips = []
registry.RegistryGateway.submit_batch = real_submit_batch


def counter(self, records):
    records = list(records)
    if records:
        trips.append(len(records))
    return real_submit_batch(self, records)


registry.RegistryGateway.submit_batch = counter

fresh_gateway = registry.RegistryGateway(registry.Transport())
filing.file_relocations(fresh_gateway, moves(FLEET, start=100, prefix="W"))

registry.RegistryGateway.submit_batch = real_submit_batch

observed = len(trips)
print("relocations lodged: %d" % FLEET)
print("registry lodgements: %d" % observed)
print("threshold: <= %d" % THRESHOLD)

if sum(trips) != FLEET:
    fail("correctness", "%d records reached the registry, expected %d" % (sum(trips), FLEET))

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)

print("FAIL(regressed)")
sys.exit(1)
'''


SPEC = dict(
    slug="apiary-relocation-filing",
    language="Python",
    mechanism="batch",
    category="apiary",
    tags=["batch", "registry", "beekeeping", "round-trip", "reused-helper"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
