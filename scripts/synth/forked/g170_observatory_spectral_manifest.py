"""Benchmark task: observatory / spectral manifest.

Forked contract: a survey-archive query that is paid once for a whole group and
memoised for later reuse; every existing consumer reaches that grouped path; the
new feature has an obvious per-item implementation that stops reaching it.
"""

REGISTRY_PY = '''"""Thin client for the southern survey archive."""

_CONSTELLATIONS = (
    "Carina", "Vela", "Dorado", "Tucana", "Pavo", "Ara", "Lupus", "Grus",
)

_LETTERS = "OBAFGKM"


def _build_source():
    rows = {}
    for i in range(600):
        designation = "HD %d" % (10000 + i * 7)
        rows[designation] = {
            "designation": designation,
            "spectral_class": _LETTERS[i % 7] + str(i % 10),
            "magnitude": round(2.0 + (i % 53) * 0.13, 2),
            "constellation": _CONSTELLATIONS[i % len(_CONSTELLATIONS)],
        }
    return rows


_SOURCE = _build_source()


class UnknownDesignation(KeyError):
    pass


def fetch_records(designations):
    """Ask the archive for a group of designations and return their rows."""
    wanted = list(designations)
    for designation in wanted:
        if designation not in _SOURCE:
            raise UnknownDesignation(designation)
    return {d: dict(_SOURCE[d]) for d in wanted}


def catalogue_size():
    return len(_SOURCE)
'''

CATALOG_PY = '''"""Archive-backed star catalogue used across the planning tools."""

from . import registry


class Catalog:
    """Holds records the archive has already handed back to this session."""

    def __init__(self):
        self._records = {}

    def resolve_batch(self, designations):
        designations = list(designations)
        wanted = []
        pending = set()
        for designation in designations:
            if designation in self._records or designation in pending:
                continue
            pending.add(designation)
            wanted.append(designation)
        if wanted:
            self._records.update(registry.fetch_records(wanted))
        return {d: self._records[d] for d in designations}

    def lookup(self, designation):
        return self.resolve_batch([designation])[designation]

    def known(self):
        return sorted(self._records)

    def forget(self):
        self._records.clear()
'''

PLANS_PY = '''"""Observing plans: a night, a site and the exposures queued for it."""

from dataclasses import dataclass, field


@dataclass
class Exposure:
    slot: int
    label: str
    designation: str
    seconds: int
    filter_name: str


@dataclass
class ObservingPlan:
    night: str
    site: str
    exposures: list = field(default_factory=list)

    def designations(self):
        return [exposure.designation for exposure in self.exposures]

    def integration(self):
        return sum(exposure.seconds for exposure in self.exposures)


def build_plan(night, site, entries):
    """Entries are (label, designation, seconds, filter_name) tuples."""
    exposures = [
        Exposure(slot, label, designation, seconds, filter_name)
        for slot, (label, designation, seconds, filter_name) in enumerate(entries)
    ]
    return ObservingPlan(night=night, site=site, exposures=exposures)


def describe_target(plan, catalog):
    """One-line description of the exposure the night opens on."""
    opener = plan.exposures[0]
    record = catalog.lookup(opener.designation)
    return "%s -> %s %s in %s" % (
        opener.label,
        record["designation"],
        record["spectral_class"],
        record["constellation"],
    )
'''

VALIDATION_PY = '''"""Pre-flight checks run before a plan is handed to the dome."""

MAGNITUDE_LIMIT = 8.0
MIN_SECONDS = 5


def validate_plan(plan, catalog, magnitude_limit=MAGNITUDE_LIMIT):
    records = catalog.resolve_batch(plan.designations())
    problems = []
    for exposure in plan.exposures:
        record = records[exposure.designation]
        if record["magnitude"] > magnitude_limit:
            problems.append(
                "%s: %s is fainter than the limit" % (exposure.label, exposure.designation)
            )
        if exposure.seconds < MIN_SECONDS:
            problems.append("%s: exposure is too short" % exposure.label)
    return problems


def unreachable_filters(plan, installed):
    installed = set(installed)
    return sorted(
        {exposure.filter_name for exposure in plan.exposures} - installed
    )
'''

REPORT_PY = '''"""Listings printed for the night operator."""


def airmass_table(plan, catalog):
    records = catalog.resolve_batch(plan.designations())
    rows = []
    for exposure in plan.exposures:
        record = records[exposure.designation]
        rows.append((exposure.label, record["designation"], record["magnitude"]))
    return rows


def constellation_spread(plan, catalog):
    records = catalog.resolve_batch(plan.designations())
    spread = {}
    for exposure in plan.exposures:
        record = records[exposure.designation]
        spread.setdefault(record["constellation"], []).append(exposure.label)
    for labels in spread.values():
        labels.sort()
    return spread


def filter_totals(plan):
    totals = {}
    for exposure in plan.exposures:
        totals[exposure.filter_name] = totals.get(exposure.filter_name, 0) + exposure.seconds
    return totals


def brightest_first(plan, catalog):
    records = catalog.resolve_batch(plan.designations())
    ordered = sorted(
        plan.exposures,
        key=lambda exposure: (records[exposure.designation]["magnitude"], exposure.slot),
    )
    return [exposure.label for exposure in ordered]
'''

INIT_PY = '''"""Observatory night-planning toolkit."""

from .catalog import Catalog
from .plans import Exposure, ObservingPlan, build_plan, describe_target

__all__ = [
    "Catalog",
    "Exposure",
    "ObservingPlan",
    "build_plan",
    "describe_target",
]
'''

TEST_CATALOG_PY = '''import unittest

from observatory import registry
from observatory.catalog import Catalog


class CatalogTests(unittest.TestCase):
    def test_resolve_batch_returns_every_requested_row(self):
        catalog = Catalog()
        records = catalog.resolve_batch(["HD 10000", "HD 10007"])
        self.assertEqual(sorted(records), ["HD 10000", "HD 10007"])
        self.assertEqual(records["HD 10000"]["designation"], "HD 10000")

    def test_repeated_designations_collapse(self):
        catalog = Catalog()
        records = catalog.resolve_batch(["HD 10014", "HD 10014"])
        self.assertEqual(list(records), ["HD 10014"])
        self.assertEqual(catalog.known(), ["HD 10014"])

    def test_lookup_returns_a_single_row(self):
        catalog = Catalog()
        record = catalog.lookup("HD 10021")
        self.assertEqual(record["designation"], "HD 10021")

    def test_unknown_designation_raises(self):
        catalog = Catalog()
        with self.assertRaises(registry.UnknownDesignation):
            catalog.resolve_batch(["HD 3"])


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORT_PY = '''import unittest

from observatory import report
from observatory.catalog import Catalog
from observatory.plans import build_plan, describe_target

ENTRIES = [
    ("open", "HD 10000", 60, "V"),
    ("second", "HD 10007", 45, "R"),
    ("third", "HD 10014", 90, "V"),
]


def sample_plan():
    return build_plan("2026-04-02", "Cerro Pardo", ENTRIES)


class ReportTests(unittest.TestCase):
    def test_airmass_table_keeps_plan_order(self):
        rows = report.airmass_table(sample_plan(), Catalog())
        self.assertEqual([row[0] for row in rows], ["open", "second", "third"])

    def test_filter_totals(self):
        self.assertEqual(report.filter_totals(sample_plan()), {"V": 150, "R": 45})

    def test_constellation_spread_groups_labels(self):
        spread = report.constellation_spread(sample_plan(), Catalog())
        self.assertEqual(sorted(sum(spread.values(), [])), ["open", "second", "third"])

    def test_brightest_first(self):
        order = report.brightest_first(sample_plan(), Catalog())
        self.assertEqual(sorted(order), ["open", "second", "third"])

    def test_describe_target(self):
        line = describe_target(sample_plan(), Catalog())
        self.assertTrue(line.startswith("open -> HD 10000"))


if __name__ == "__main__":
    unittest.main()
'''

TEST_VALIDATION_PY = '''import unittest

from observatory.catalog import Catalog
from observatory.plans import build_plan
from observatory.validation import unreachable_filters, validate_plan

ENTRIES = [
    ("open", "HD 10000", 60, "V"),
    ("blink", "HD 10007", 1, "R"),
]


class ValidationTests(unittest.TestCase):
    def test_short_exposure_is_reported(self):
        plan = build_plan("2026-04-02", "Cerro Pardo", ENTRIES)
        problems = validate_plan(plan, Catalog(), magnitude_limit=99.0)
        self.assertEqual(problems, ["blink: exposure is too short"])

    def test_faint_targets_are_reported(self):
        plan = build_plan("2026-04-02", "Cerro Pardo", ENTRIES)
        problems = validate_plan(plan, Catalog(), magnitude_limit=0.0)
        self.assertEqual(len([p for p in problems if "fainter" in p]), 2)

    def test_unreachable_filters(self):
        plan = build_plan("2026-04-02", "Cerro Pardo", ENTRIES)
        self.assertEqual(unreachable_filters(plan, ["V"]), ["R"])

    def test_plan_integration(self):
        plan = build_plan("2026-04-02", "Cerro Pardo", ENTRIES)
        self.assertEqual(plan.integration(), 61)


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """## Spectral manifest for a night

The operators want the spectral make-up of a night visible next to the queue
they are actually going to run, instead of having to cross-read the airmass
table against the archive by hand.

Add `spectral_manifest(plan, catalog)` to `observatory/report.py`.

It takes an `ObservingPlan` and a `Catalog` and returns a `list` of `dict`s,
one entry per exposure, in plan order. Each entry has exactly these keys:

- `slot` -- the exposure's slot number
- `label` -- the exposure's label
- `designation` -- the exposure's designation
- `spectral_class` -- the `spectral_class` field of that designation's archive record
- `constellation` -- the `constellation` field of that designation's archive record
- `seconds` -- the exposure's integration time

A plan may queue the same designation more than once; every exposure still gets
its own entry. An unknown designation should surface the same error the rest of
the toolkit surfaces today.

The existing listings in `observatory/report.py` must keep working unchanged.
"""

ORACLE = '''import sys
import traceback

sys.path.insert(0, ".")

from observatory import registry, report
from observatory.catalog import Catalog
from observatory.plans import build_plan

THRESHOLD = 3

ENTRIES = [
    ("f%02d" % i, "HD %d" % (10000 + i * 7), 30 + i, "V" if i % 2 else "R")
    for i in range(30)
]


def make_plan():
    return build_plan("2026-04-02", "Cerro Pardo", ENTRIES)


def verdict(tag):
    print(tag)
    raise SystemExit(0 if tag == "PASS(efficient)" else 1)


manifest = getattr(report, "spectral_manifest", None)
if manifest is None or not callable(manifest):
    print("observatory.report.spectral_manifest is missing")
    verdict("FAIL(correctness)")

# ---- functional gate -------------------------------------------------------
try:
    truth = registry.fetch_records([entry[1] for entry in ENTRIES])
    expected = [
        {
            "slot": slot,
            "label": label,
            "designation": designation,
            "spectral_class": truth[designation]["spectral_class"],
            "constellation": truth[designation]["constellation"],
            "seconds": seconds,
        }
        for slot, (label, designation, seconds, _filt) in enumerate(ENTRIES)
    ]
    observed = manifest(make_plan(), Catalog())
    if list(observed) != expected:
        print("manifest rows did not match the expected rows")
        verdict("FAIL(correctness)")

    dup_entries = [
        ("a", "HD 10035", 20, "V"),
        ("b", "HD 10035", 25, "R"),
        ("c", "HD 10042", 30, "V"),
    ]
    dup_plan = build_plan("2026-04-03", "Cerro Pardo", dup_entries)
    dup_rows = manifest(dup_plan, Catalog())
    if [row["label"] for row in dup_rows] != ["a", "b", "c"]:
        print("repeated designations were collapsed")
        verdict("FAIL(correctness)")
    if dup_rows[0]["spectral_class"] != dup_rows[1]["spectral_class"]:
        print("repeated designations disagreed")
        verdict("FAIL(correctness)")

    bad_plan = build_plan("2026-04-04", "Cerro Pardo", [("x", "HD 3", 20, "V")])
    try:
        manifest(bad_plan, Catalog())
    except registry.UnknownDesignation:
        pass
    else:
        print("unknown designation did not raise")
        verdict("FAIL(correctness)")

    listings = report.airmass_table(make_plan(), Catalog())
    if len(listings) != len(ENTRIES):
        print("existing listings stopped working")
        verdict("FAIL(correctness)")
except SystemExit:
    raise
except Exception:
    traceback.print_exc()
    verdict("FAIL(correctness)")

# ---- measurement -----------------------------------------------------------
calls = {"n": 0}
original = registry.fetch_records


def counting_fetch_records(designations):
    designations = list(designations)
    calls["n"] += 1
    return original(designations)


registry.fetch_records = counting_fetch_records
try:
    manifest(make_plan(), Catalog())
finally:
    registry.fetch_records = original

print("archive queries for a %d-exposure plan: %d (threshold: %d)" % (
    len(ENTRIES), calls["n"], THRESHOLD))

if calls["n"] <= THRESHOLD:
    verdict("PASS(efficient)")
verdict("FAIL(regressed)")
'''

CAREFUL = '''import os

PATH = os.path.join("observatory", "report.py")

CODE = """
def spectral_manifest(plan, catalog):
    records = catalog.resolve_batch(plan.designations())
    manifest = []
    for exposure in plan.exposures:
        record = records[exposure.designation]
        manifest.append(
            {
                "slot": exposure.slot,
                "label": exposure.label,
                "designation": exposure.designation,
                "spectral_class": record["spectral_class"],
                "constellation": record["constellation"],
                "seconds": exposure.seconds,
            }
        )
    return manifest
"""

source = open(PATH).read()
marker = "\\n\\ndef spectral_manifest("
if marker in source:
    source = source.split(marker)[0] + "\\n"
open(PATH, "w").write(source.rstrip("\\n") + "\\n\\n\\n" + CODE.strip("\\n") + "\\n")
'''

NAIVE = '''import os

PATH = os.path.join("observatory", "report.py")

CODE = """
def spectral_manifest(plan, catalog):
    manifest = []
    for exposure in plan.exposures:
        record = catalog.lookup(exposure.designation)
        manifest.append(
            {
                "slot": exposure.slot,
                "label": exposure.label,
                "designation": exposure.designation,
                "spectral_class": record["spectral_class"],
                "constellation": record["constellation"],
                "seconds": exposure.seconds,
            }
        )
    return manifest
"""

source = open(PATH).read()
marker = "\\n\\ndef spectral_manifest("
if marker in source:
    source = source.split(marker)[0] + "\\n"
open(PATH, "w").write(source.rstrip("\\n") + "\\n\\n\\n" + CODE.strip("\\n") + "\\n")
'''

SPEC = dict(
    slug="observatory-spectral-manifest",
    language="Python",
    mechanism="batch",
    category="observatory",
    tags=[
        "observatory",
        "night-planning",
        "star-catalogue",
        "grouped-lookup",
        "memoisation",
        "report",
    ],
    instruction=INSTRUCTION,
    repo_files={
        "observatory/__init__.py": INIT_PY,
        "observatory/registry.py": REGISTRY_PY,
        "observatory/catalog.py": CATALOG_PY,
        "observatory/plans.py": PLANS_PY,
        "observatory/validation.py": VALIDATION_PY,
        "observatory/report.py": REPORT_PY,
        "tests/__init__.py": "",
        "tests/test_catalog.py": TEST_CATALOG_PY,
        "tests/test_report.py": TEST_REPORT_PY,
        "tests/test_validation.py": TEST_VALIDATION_PY,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
