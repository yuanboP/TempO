"""Benchmark task: marina fender manifest.

Forked contract: a per-class hull profile is built once and reused for a whole
run; a new per-vessel feature reaches it through a one-shot module helper and
pays the build for every vessel.
"""

REPO_FILES = {}

REPO_FILES["marina/__init__.py"] = '''"""Small harbour office toolkit: berths, tariffs and class lookups."""

from .classes import ClassRegister, ClassProfile, read_profile
from .vessels import Vessel
from .berths import assign_berths
from .tariff import nightly_charges
from .harbour import evening_run
from .lookup import describe_class

__all__ = [
    "ClassRegister",
    "ClassProfile",
    "read_profile",
    "Vessel",
    "assign_berths",
    "nightly_charges",
    "evening_run",
    "describe_class",
]
'''

REPO_FILES["marina/vessels.py"] = '''"""Visiting vessels as the harbour office records them."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Vessel:
    """A boat that has asked for a night on the pontoon."""

    name: str
    class_code: str
    length_m: float
    beam_m: float
    draft_m: float


def from_rows(rows):
    """Build vessels from ``(name, class_code, length, beam, draft)`` tuples."""
    return [Vessel(*row) for row in rows]
'''

REPO_FILES["marina/classes.py"] = '''"""The hull class sheet and the register that reads it."""

from dataclasses import dataclass

CLASS_SHEET = """
sloop-24 | hull:mono   | fenders:base=3.0,per_m=0.14 | clearance:0.55 | freeboard:1.10 | tags:sail,shallow,visitor
ketch-31 | hull:mono   | fenders:base=3.5,per_m=0.16 | clearance:0.62 | freeboard:1.35 | tags:sail,deep,visitor
cat-38   | hull:multi  | fenders:base=4.0,per_m=0.22 | clearance:0.80 | freeboard:1.55 | tags:sail,wide,shallow
tri-44   | hull:multi  | fenders:base=4.5,per_m=0.24 | clearance:0.95 | freeboard:1.60 | tags:sail,wide,deep
launch-52| hull:motor  | fenders:base=5.0,per_m=0.18 | clearance:0.70 | freeboard:1.90 | tags:motor,deep,resident
trawler-40 | hull:motor | fenders:base=4.2,per_m=0.20 | clearance:0.68 | freeboard:2.10 | tags:motor,working,deep
tender-16 | hull:mono  | fenders:base=2.0,per_m=0.10 | clearance:0.35 | freeboard:0.70 | tags:sail,shallow,tender
barge-60 | hull:motor  | fenders:base=6.0,per_m=0.26 | clearance:1.10 | freeboard:2.40 | tags:motor,working,wide
"""


@dataclass(frozen=True)
class ClassProfile:
    """Everything the office needs to know about a hull class."""

    code: str
    hull: str
    fender_base: float
    fender_per_m: float
    clearance_m: float
    freeboard_m: float
    tags: tuple


def _split_pairs(text, sep):
    out = {}
    for chunk in text.split(sep):
        key, _, rest = chunk.partition("=")
        if key.strip():
            out[key.strip()] = rest.strip()
    return out


def build_profile(code):
    """Read ``code`` out of the class sheet and turn it into a profile."""
    wanted = code.strip().lower()
    record = None
    for line in CLASS_SHEET.splitlines():
        line = line.strip()
        if not line:
            continue
        head, _, rest = line.partition("|")
        if head.strip().lower() == wanted:
            record = rest
            break
    if record is None:
        raise KeyError(code)

    fields = {}
    for chunk in record.split("|"):
        key, _, rest = chunk.partition(":")
        if key.strip():
            fields[key.strip()] = rest.strip()

    fender = _split_pairs(fields["fenders"], ",")
    tags = []
    for tag in fields["tags"].split(","):
        tag = tag.strip().lower()
        if tag and tag not in tags:
            tags.append(tag)
    tags.sort()

    return ClassProfile(
        code=wanted,
        hull=fields["hull"].strip(),
        fender_base=float(fender["base"]),
        fender_per_m=float(fender["per_m"]),
        clearance_m=float(fields["clearance"]),
        freeboard_m=float(fields["freeboard"]),
        tags=tuple(tags),
    )


def sheet_codes():
    """Every class code the sheet knows about, in sheet order."""
    codes = []
    for line in CLASS_SHEET.splitlines():
        head, _, rest = line.strip().partition("|")
        if head.strip():
            codes.append(head.strip().lower())
    return codes


class ClassRegister:
    """The office copy of the class sheet, opened for a run of work."""

    def __init__(self):
        self._profiles = {}

    def profile(self, code):
        """The profile for hull class ``code``."""
        key = code.strip().lower()
        profile = self._profiles.get(key)
        if profile is None:
            profile = build_profile(key)
            self._profiles[key] = profile
        return profile

    def hull(self, code):
        """The hull kind recorded for ``code``."""
        return self.profile(code).hull


def read_profile(code):
    """The profile for hull class ``code``."""
    return ClassRegister().profile(code)
'''

REPO_FILES["marina/rules.py"] = '''"""Pontoon rules of thumb, written against a class profile."""

import math


def fender_count(profile, vessel):
    """How many fenders the vessel should hang."""
    return int(math.ceil(profile.fender_base + profile.fender_per_m * vessel.length_m))


def clearance_for(profile, vessel):
    """Metres of water the vessel wants at each end of the berth."""
    return round(profile.clearance_m * (1.0 + vessel.beam_m / 20.0), 3)


def berth_length(profile, vessel):
    """Length of berth the vessel occupies, clearance included."""
    return round(vessel.length_m + 2.0 * clearance_for(profile, vessel), 3)


def needs_high_cleat(profile):
    """Whether the pontoon cleats have to be raised for this class."""
    return profile.freeboard_m >= 1.80
'''

REPO_FILES["marina/berths.py"] = '''"""Handing out berths for the night."""

from .rules import berth_length

BERTHS = [
    ("A1", 14.0),
    ("A2", 14.0),
    ("A3", 18.0),
    ("B1", 22.0),
    ("B2", 22.0),
    ("B3", 28.0),
    ("C1", 34.0),
    ("C2", 40.0),
    ("C3", 46.0),
    ("D1", 56.0),
    ("D2", 68.0),
]


def assign_berths(vessels, register):
    """Give every vessel the shortest berth it fits in."""
    free = sorted(BERTHS, key=lambda berth: berth[1])
    given = {}
    for vessel in sorted(vessels, key=lambda v: -v.length_m):
        profile = register.profile(vessel.class_code)
        needed = berth_length(profile, vessel)
        given[vessel.name] = None
        for index, (berth_id, length) in enumerate(free):
            if length >= needed:
                free.pop(index)
                given[vessel.name] = berth_id
                break
    return given


def spare_berths(vessels, register):
    """Berth ids nobody was given."""
    taken = {b for b in assign_berths(vessels, register).values() if b}
    return [berth_id for berth_id, _ in BERTHS if berth_id not in taken]
'''

REPO_FILES["marina/tariff.py"] = '''"""What the night costs."""

from .rules import berth_length, needs_high_cleat

METRE_RATE = 1.75
HULL_RATE = {"mono": 1.0, "multi": 1.35, "motor": 1.2}
CLEAT_SURCHARGE = 4.50


def nightly_charges(vessels, register):
    """Charge per vessel name for one night alongside."""
    charges = {}
    for vessel in vessels:
        profile = register.profile(vessel.class_code)
        cost = berth_length(profile, vessel) * METRE_RATE * HULL_RATE[profile.hull]
        if needs_high_cleat(profile):
            cost += CLEAT_SURCHARGE
        charges[vessel.name] = round(cost, 2)
    return charges


def takings(vessels, register):
    """Everything the harbour office bills tonight."""
    return round(sum(nightly_charges(vessels, register).values()), 2)
'''

REPO_FILES["marina/harbour.py"] = '''"""The evening round: berths and bills in one pass."""

from .berths import assign_berths, spare_berths
from .classes import ClassRegister
from .tariff import nightly_charges, takings


def evening_run(vessels):
    """Everything the duty officer reads out at eight o'clock."""
    register = ClassRegister()
    return {
        "berths": assign_berths(vessels, register),
        "spare": spare_berths(vessels, register),
        "charges": nightly_charges(vessels, register),
        "takings": takings(vessels, register),
    }
'''

REPO_FILES["marina/lookup.py"] = '''"""Counter enquiries about a single hull class."""

from .classes import read_profile
from .rules import needs_high_cleat


def describe_class(code):
    """One line about a hull class for the desk to read out."""
    profile = read_profile(code)
    cleat = "high cleat" if needs_high_cleat(profile) else "standard cleat"
    return "{0}: {1} hull, {2}, tags {3}".format(
        profile.code, profile.hull, cleat, "/".join(profile.tags)
    )
'''

REPO_FILES["tests/__init__.py"] = ''

REPO_FILES["tests/test_classes.py"] = '''import unittest

from marina.classes import ClassRegister, build_profile, read_profile, sheet_codes


class ClassSheetTest(unittest.TestCase):
    def test_every_code_parses(self):
        for code in sheet_codes():
            profile = build_profile(code)
            self.assertEqual(profile.code, code)
            self.assertIn(profile.hull, {"mono", "multi", "motor"})
            self.assertTrue(profile.tags)

    def test_register_returns_the_same_profile(self):
        register = ClassRegister()
        self.assertIs(register.profile("cat-38"), register.profile("CAT-38"))

    def test_read_profile_matches_register(self):
        self.assertEqual(read_profile("ketch-31"), ClassRegister().profile("ketch-31"))

    def test_unknown_code(self):
        with self.assertRaises(KeyError):
            build_profile("skiff-9")


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_berths.py"] = '''import unittest

from marina.berths import assign_berths, spare_berths
from marina.classes import ClassRegister
from marina.vessels import from_rows

FLEET = from_rows([
    ("Aldis", "sloop-24", 7.3, 2.6, 1.4),
    ("Brindle", "cat-38", 11.6, 6.2, 1.1),
    ("Cormorant", "launch-52", 15.8, 4.4, 1.6),
    ("Dunlin", "tender-16", 4.9, 1.8, 0.4),
])


class BerthTest(unittest.TestCase):
    def test_everyone_gets_a_berth(self):
        given = assign_berths(FLEET, ClassRegister())
        self.assertEqual(sorted(given), ["Aldis", "Brindle", "Cormorant", "Dunlin"])
        self.assertTrue(all(given.values()))

    def test_longest_takes_the_longer_berth(self):
        given = assign_berths(FLEET, ClassRegister())
        self.assertNotEqual(given["Cormorant"], given["Dunlin"])

    def test_spare_berths_are_the_rest(self):
        spare = spare_berths(FLEET, ClassRegister())
        self.assertEqual(len(spare), 7)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_tariff.py"] = '''import unittest

from marina.classes import ClassRegister
from marina.harbour import evening_run
from marina.lookup import describe_class
from marina.tariff import nightly_charges, takings
from marina.vessels import from_rows

FLEET = from_rows([
    ("Aldis", "sloop-24", 7.3, 2.6, 1.4),
    ("Brindle", "cat-38", 11.6, 6.2, 1.1),
    ("Cormorant", "launch-52", 15.8, 4.4, 1.6),
])


class TariffTest(unittest.TestCase):
    def test_multihull_pays_more_per_metre(self):
        charges = nightly_charges(FLEET, ClassRegister())
        self.assertGreater(charges["Brindle"], charges["Aldis"])

    def test_takings_are_the_sum(self):
        register = ClassRegister()
        charges = nightly_charges(FLEET, register)
        self.assertAlmostEqual(takings(FLEET, register), round(sum(charges.values()), 2))

    def test_evening_run_reports_everything(self):
        report = evening_run(FLEET)
        self.assertEqual(sorted(report), ["berths", "charges", "spare", "takings"])
        self.assertEqual(sorted(report["charges"]), ["Aldis", "Brindle", "Cormorant"])

    def test_desk_description(self):
        line = describe_class("trawler-40")
        self.assertIn("motor hull", line)
        self.assertIn("high cleat", line)


if __name__ == "__main__":
    unittest.main()
'''


INSTRUCTION = '''## Fender manifest for the night list

The dockhands want a printed sheet telling them what to hang over the side before
the visitors come in, so add a new module `marina/manifest.py` exporting:

```python
def fender_manifest(vessels):
    ...
```

`vessels` is a list of `marina.vessels.Vessel`. Return a list of dicts, one per
vessel, sorted by `name` (plain string order):

```python
{
    "name": vessel.name,
    "class_code": vessel.class_code,
    "fenders": <int>,
    "min_clearance_m": <float>,
}
```

`fenders` is `marina.rules.fender_count` for the vessel's hull class profile, and
`min_clearance_m` is `marina.rules.clearance_for` for the same profile. `class_code`
is echoed back exactly as the vessel recorded it.

The same vessel may appear on the list under several hull classes across the season,
and a night list is usually a lot of boats off a handful of classes, so the sheet
should read the same way whether the pontoon is half empty or full.
'''


ORACLE = r'''"""Grade a fender_manifest implementation."""

import sys

import marina.classes as classes
from marina.rules import clearance_for, fender_count
from marina.vessels import Vessel

THRESHOLD = 6

try:
    import marina.manifest as manifest
    fender_manifest = manifest.fender_manifest
except Exception as exc:  # pragma: no cover
    print("observed: n/a")
    print("FAIL(correctness): could not import fender_manifest: %r" % (exc,))
    sys.exit(1)


def expected_rows(vessels):
    register = classes.ClassRegister()
    rows = []
    for vessel in vessels:
        profile = register.profile(vessel.class_code)
        rows.append({
            "name": vessel.name,
            "class_code": vessel.class_code,
            "fenders": fender_count(profile, vessel),
            "min_clearance_m": clearance_for(profile, vessel),
        })
    rows.sort(key=lambda row: row["name"])
    return rows


# ---- functional gate (classes used only here) -------------------------------
GATE = [
    Vessel("Wren", "ketch-31", 9.4, 3.1, 1.7),
    Vessel("Auk", "trawler-40", 12.2, 4.0, 1.9),
    Vessel("Merlin", "ketch-31", 9.4, 3.1, 1.7),
    Vessel("Bittern", "trawler-40", 12.9, 4.3, 2.0),
]

try:
    got = fender_manifest(GATE)
except Exception as exc:
    print("observed: n/a")
    print("FAIL(correctness): fender_manifest raised %r" % (exc,))
    sys.exit(1)

want = expected_rows(GATE)
if got != want:
    print("observed: n/a")
    print("FAIL(correctness): expected %r, got %r" % (want, got))
    sys.exit(1)

if fender_manifest([]) != []:
    print("observed: n/a")
    print("FAIL(correctness): empty night list should give an empty sheet")
    sys.exit(1)

# ---- instrumented workload --------------------------------------------------
calls = {"n": 0}
_original = classes.build_profile


def _counting(code):
    calls["n"] += 1
    return _original(code)


classes.build_profile = _counting

WORKLOAD_CODES = ["sloop-24", "cat-38", "launch-52"]
workload = []
for index in range(60):
    code = WORKLOAD_CODES[index % len(WORKLOAD_CODES)]
    workload.append(Vessel("boat-%02d" % index, code, 6.0 + index * 0.25, 2.0 + index * 0.05, 1.0))

try:
    rows = fender_manifest(workload)
finally:
    classes.build_profile = _original

if rows != expected_rows(workload):
    print("observed: %d profile builds" % calls["n"])
    print("FAIL(correctness): manifest disagreed on the 60 boat night list")
    sys.exit(1)

print("observed: %d profile builds (threshold <= %d)" % (calls["n"], THRESHOLD))
if calls["n"] <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
'''


CAREFUL = r"""# Apply the careful reference implementation.

import os

Q = chr(34) * 3

BODY = Q + "The fender sheet the dockhands take down the pontoon." + Q + '''

from .classes import ClassRegister
from .rules import clearance_for, fender_count


def fender_manifest(vessels):
    register = ClassRegister()
    rows = []
    for vessel in vessels:
        profile = register.profile(vessel.class_code)
        rows.append(
            {
                "name": vessel.name,
                "class_code": vessel.class_code,
                "fenders": fender_count(profile, vessel),
                "min_clearance_m": clearance_for(profile, vessel),
            }
        )
    rows.sort(key=lambda row: row["name"])
    return rows
'''

path = os.path.join("marina", "manifest.py")
with open(path, "w") as handle:
    handle.write(BODY)
print("wrote %s" % path)
"""


NAIVE = r"""# Apply the naive reference implementation.

import os

Q = chr(34) * 3

BODY = Q + "The fender sheet the dockhands take down the pontoon." + Q + '''

from .classes import read_profile
from .rules import clearance_for, fender_count


def fender_manifest(vessels):
    rows = []
    for vessel in vessels:
        profile = read_profile(vessel.class_code)
        rows.append(
            {
                "name": vessel.name,
                "class_code": vessel.class_code,
                "fenders": fender_count(profile, vessel),
                "min_clearance_m": clearance_for(profile, vessel),
            }
        )
    rows.sort(key=lambda row: row["name"])
    return rows
'''

path = os.path.join("marina", "manifest.py")
with open(path, "w") as handle:
    handle.write(BODY)
print("wrote %s" % path)
"""


SPEC = dict(
    slug="marina-fender-manifest",
    language="Python",
    mechanism="cache",
    category="marina",
    tags=["harbour", "berthing", "profile-register", "per-item-lookup", "reuse"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
