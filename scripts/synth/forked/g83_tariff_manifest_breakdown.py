"""Benchmark task: tariff-manifest-breakdown.

A rate card compiles into a per-zone ladder. The pricing modules read that
ladder; the manifest breakdown feature can be written so that it does not.
"""

INSTRUCTION = r'''
## Manifest breakdown

Operations reconciles a customer's manifest against the card it was quoted on, and
they want the arithmetic laid out movement by movement rather than as one figure
per shipment.

Add `explain_manifest(card, shipments)` to `tariffkit/manifest.py`. It takes a
`RateCard` and an iterable of `Shipment` records and returns one breakdown per
movement, in the order the movements were given.

Each breakdown must expose:

- `reference` -- the movement's reference, unchanged
- `zone` -- the movement's zone, unchanged
- `billable_kg` -- the movement's billable weight, as an `int`
- `codes` -- the accessorial codes carried by that movement, as a tuple
- `base_cents` -- the ladder charge for that weight in that zone
- `surcharge_cents` -- the accessorial charge for that movement
- `total_cents` -- `base_cents + surcharge_cents`

Rules:

- Accessorial codes on a movement apply to that movement alone. Codes published
  as standing on the card itself are not charged to a movement that does not
  carry them, exactly as `quote_shipments` already treats them.
- A weight above the published ladder ceiling prices at the ceiling.
- An unpublished zone or an unknown accessorial code raises, as elsewhere.

Totals must agree with what `quote_shipments` returns for the same card and the
same movements.
'''[1:]

# tariffkit/__init__.py
FILE_0 = r'''
"""tariffkit -- drayage tariff pricing for inland container moves."""

from .cards import Band, RateCard, apply_accessorials
from .compiler import CompiledTariff, compile_card, price_line, surcharge_for
from .shipments import BilledLine, Shipment

__all__ = [
    "Band",
    "BilledLine",
    "CompiledTariff",
    "RateCard",
    "Shipment",
    "apply_accessorials",
    "compile_card",
    "price_line",
    "surcharge_for",
]
'''[1:]

# tariffkit/audit.py
FILE_1 = r'''
"""Checking carrier invoices back against the card they cite."""

from dataclasses import dataclass

from .compiler import price_line


@dataclass
class Finding:
    reference: str
    expected_cents: int
    billed_cents: int

    @property
    def delta_cents(self):
        return self.billed_cents - self.expected_cents


def audit_lines(card, lines):
    """Return a finding for every invoice line that misses the card."""
    ladder = card.compiled()
    findings = []
    for line in lines:
        priced = ladder.with_accessorials(line.codes)
        base, surcharge = price_line(priced, line.zone, line.billable_kg)
        expected = base + surcharge
        if line.billed_cents != expected:
            findings.append(Finding(line.reference, expected, line.billed_cents))
    return findings


def recovery_cents(card, lines):
    """How much the audit says was overbilled."""
    return sum(f.delta_cents for f in audit_lines(card, lines) if f.delta_cents > 0)
'''[1:]

# tariffkit/cards.py
FILE_2 = r'''
"""Published rate cards."""

from dataclasses import dataclass, field, replace

from . import compiler


@dataclass
class Band:
    max_kg: int
    cents_per_kg: int


@dataclass
class RateCard:
    code: str
    bands: tuple
    zone_uplift: dict
    accessorials: tuple = ()
    _ladder: object = field(default=None, init=False, repr=False, compare=False)

    def compiled(self):
        """The compiled form of this card."""
        if self._ladder is None:
            self._ladder = compiler.compile_card(self)
        return self._ladder


def apply_accessorials(card, codes):
    """Return a card whose standing accessorial set is ``codes``."""
    return replace(card, accessorials=tuple(codes))
'''[1:]

# tariffkit/compiler.py
FILE_3 = r'''
"""Turns a published rate card into the ladder the pricing modules read."""

from dataclasses import dataclass, replace

from .tables import ACCESSORIALS, LADDER_CEILING_KG, basis


class UnknownAccessorial(KeyError):
    """Raised when a movement carries a code no tariff publishes."""


@dataclass(frozen=True)
class CompiledTariff:
    card_code: str
    ladder: dict
    accessorials: tuple
    uplift_bps: int
    flat_cents: int

    def with_accessorials(self, codes):
        """Return this tariff with ``codes`` standing in for its own."""
        codes = tuple(codes)
        uplift, flat = surcharge_for(codes)
        return replace(
            self, accessorials=codes, uplift_bps=uplift, flat_cents=flat
        )

    def zones(self):
        return tuple(sorted(self.ladder))


def surcharge_for(codes):
    """Total the uplift and flat charge carried by ``codes``."""
    uplift = 0
    flat = 0
    for code in codes:
        entry = ACCESSORIALS.get(code)
        if entry is None:
            raise UnknownAccessorial(code)
        uplift += entry[0]
        flat += entry[1]
    return uplift, flat


def compile_card(card):
    """Expand ``card`` into a per-zone cumulative ladder."""
    bands = sorted(card.bands, key=lambda band: band.max_kg)
    if not bands:
        raise ValueError("rate card %r publishes no bands" % (card.code,))
    ladder = {}
    for zone, zone_bps in sorted(card.zone_uplift.items()):
        rung = [0]
        running = 0
        for kg in range(1, LADDER_CEILING_KG + 1):
            rate = bands[-1].cents_per_kg
            for band in bands:
                if kg <= band.max_kg:
                    rate = band.cents_per_kg
                    break
            running += rate + basis(rate, zone_bps)
            rung.append(running)
        ladder[zone] = tuple(rung)
    uplift, flat = surcharge_for(tuple(card.accessorials))
    return CompiledTariff(
        card.code, ladder, tuple(card.accessorials), uplift, flat
    )


def price_line(tariff, zone, billable_kg):
    """Return ``(base_cents, surcharge_cents)`` for one movement."""
    rung = tariff.ladder.get(zone)
    if rung is None:
        raise KeyError("zone %r is not on card %r" % (zone, tariff.card_code))
    kg = int(billable_kg)
    if kg < 0:
        kg = 0
    elif kg > len(rung) - 1:
        kg = len(rung) - 1
    base = rung[kg]
    return base, basis(base, tariff.uplift_bps) + tariff.flat_cents
'''[1:]

# tariffkit/manifest.py
FILE_4 = r'''
"""Manifest-level reporting."""

from dataclasses import dataclass

from .cards import apply_accessorials
from .compiler import compile_card, price_line
from .tables import LADDER_CEILING_KG


@dataclass
class CardSummary:
    card_code: str
    standing_codes: tuple
    zones: tuple
    ceiling_cents: dict


def summarise_card(card, standing_codes=()):
    """Describe ``card`` as it prices with ``standing_codes`` in force."""
    tariff = compile_card(apply_accessorials(card, standing_codes))
    ceiling = {}
    for zone in tariff.zones():
        base, surcharge = price_line(tariff, zone, LADDER_CEILING_KG)
        ceiling[zone] = base + surcharge
    return CardSummary(
        tariff.card_code, tariff.accessorials, tariff.zones(), ceiling
    )


def zone_spread(card, standing_codes=()):
    """Gap between the dearest and cheapest zone at the ladder ceiling."""
    ceiling = summarise_card(card, standing_codes).ceiling_cents
    return max(ceiling.values()) - min(ceiling.values())
'''[1:]

# tariffkit/quoting.py
FILE_5 = r'''
"""Quoting a manifest against a published card."""

from dataclasses import dataclass

from .compiler import price_line


@dataclass
class Quote:
    reference: str
    zone: str
    total_cents: int


def quote_shipments(card, shipments):
    """Quote every movement in ``shipments`` against ``card``."""
    ladder = card.compiled()
    quotes = []
    for shipment in shipments:
        priced = ladder.with_accessorials(shipment.codes)
        base, surcharge = price_line(priced, shipment.zone, shipment.billable_kg)
        quotes.append(Quote(shipment.reference, shipment.zone, base + surcharge))
    return quotes


def manifest_total(card, shipments):
    """Total of every quote on the manifest."""
    return sum(quote.total_cents for quote in quote_shipments(card, shipments))
'''[1:]

# tariffkit/shipments.py
FILE_6 = r'''
"""Movement records handed to the pricing modules."""

from dataclasses import dataclass, field


@dataclass
class Shipment:
    reference: str
    zone: str
    billable_kg: int
    codes: tuple = ()


@dataclass
class BilledLine:
    reference: str
    zone: str
    billable_kg: int
    billed_cents: int
    codes: tuple = field(default=())
'''[1:]

# tariffkit/tables.py
FILE_7 = r'''
"""Static reference data shared by the tariff modules."""

ZONES = ("A", "B", "C", "D", "E", "F")

# accessorial code -> (uplift in basis points, flat charge in cents)
ACCESSORIALS = {
    "LFT": (150, 1200),
    "RES": (0, 3500),
    "HAZ": (400, 2500),
    "APT": (75, 900),
    "IND": (0, 0),
    "OVR": (250, 4100),
}

# highest billable weight a published ladder covers
LADDER_CEILING_KG = 900


def basis(amount_cents, bps):
    """Apply a basis-point uplift to ``amount_cents``, rounding half up."""
    return (amount_cents * bps + 5000) // 10000
'''[1:]

# tests/__init__.py
FILE_8 = r'''
'''[1:]

# tests/fixtures.py
FILE_9 = r'''
from tariffkit.cards import Band, RateCard
from tariffkit.shipments import BilledLine, Shipment

ZONE_UPLIFT = {"A": 0, "B": 120, "C": 250, "D": 410, "E": 600, "F": 875}

BANDS = (
    Band(25, 310),
    Band(100, 240),
    Band(300, 195),
    Band(900, 160),
)


def sample_card(accessorials=()):
    return RateCard("INL-2231", BANDS, dict(ZONE_UPLIFT), tuple(accessorials))


def sample_shipments():
    return [
        Shipment("MV-0001", "A", 18),
        Shipment("MV-0002", "C", 240, ("LFT",)),
        Shipment("MV-0003", "F", 875, ("HAZ", "RES")),
        Shipment("MV-0004", "B", 96, ()),
        Shipment("MV-0005", "D", 301, ("APT",)),
    ]


def sample_lines():
    return [
        BilledLine("MV-0001", "A", 18, 6100),
        BilledLine("MV-0002", "C", 240, 99999, ("LFT",)),
    ]
'''[1:]

# tests/test_audit.py
FILE_10 = r'''
import unittest

from tariffkit.audit import audit_lines, recovery_cents
from tariffkit.quoting import quote_shipments
from tariffkit.shipments import BilledLine, Shipment

from .fixtures import sample_card, sample_lines


class AuditTests(unittest.TestCase):
    def test_correct_line_produces_no_finding(self):
        card = sample_card()
        shipment = Shipment("MV-9000", "D", 210, ("APT",))
        billed = quote_shipments(card, [shipment])[0].total_cents
        line = BilledLine("MV-9000", "D", 210, billed, ("APT",))
        self.assertEqual(audit_lines(card, [line]), [])

    def test_overbilled_line_is_flagged(self):
        findings = audit_lines(sample_card(), sample_lines())
        self.assertEqual([f.reference for f in findings], ["MV-0001", "MV-0002"])

    def test_recovery_only_counts_overbilling(self):
        card = sample_card()
        shipment = Shipment("MV-9001", "A", 40)
        billed = quote_shipments(card, [shipment])[0].total_cents
        over = BilledLine("MV-9001", "A", 40, billed + 250)
        under = BilledLine("MV-9002", "A", 40, billed - 100)
        self.assertEqual(recovery_cents(card, [over, under]), 250)


if __name__ == "__main__":
    unittest.main()
'''[1:]

# tests/test_compiler.py
FILE_11 = r'''
import unittest

from tariffkit.compiler import (
    UnknownAccessorial,
    compile_card,
    price_line,
    surcharge_for,
)
from tariffkit.tables import LADDER_CEILING_KG

from .fixtures import sample_card


class CompileTests(unittest.TestCase):
    def test_ladder_covers_every_zone_to_the_ceiling(self):
        tariff = compile_card(sample_card())
        self.assertEqual(tariff.zones(), ("A", "B", "C", "D", "E", "F"))
        for rung in tariff.ladder.values():
            self.assertEqual(len(rung), LADDER_CEILING_KG + 1)
            self.assertEqual(rung[0], 0)

    def test_ladder_is_monotonic(self):
        tariff = compile_card(sample_card())
        rung = tariff.ladder["C"]
        self.assertTrue(all(b >= a for a, b in zip(rung, rung[1:])))

    def test_zone_uplift_raises_the_ladder(self):
        tariff = compile_card(sample_card())
        self.assertGreater(tariff.ladder["F"][500], tariff.ladder["A"][500])

    def test_band_boundaries(self):
        tariff = compile_card(sample_card())
        rung = tariff.ladder["A"]
        self.assertEqual(rung[25] - rung[24], 310)
        self.assertEqual(rung[26] - rung[25], 240)

    def test_surcharge_totals(self):
        self.assertEqual(surcharge_for(()), (0, 0))
        self.assertEqual(surcharge_for(("LFT", "RES")), (150, 4700))

    def test_unknown_code_rejected(self):
        with self.assertRaises(UnknownAccessorial):
            surcharge_for(("ZZZ",))

    def test_price_line_clamps_above_the_ceiling(self):
        tariff = compile_card(sample_card())
        self.assertEqual(
            price_line(tariff, "B", 5000), price_line(tariff, "B", LADDER_CEILING_KG)
        )

    def test_price_line_rejects_unpublished_zone(self):
        tariff = compile_card(sample_card())
        with self.assertRaises(KeyError):
            price_line(tariff, "Z", 10)


class DerivedTariffTests(unittest.TestCase):
    def test_with_accessorials_replaces_the_set(self):
        tariff = compile_card(sample_card(("RES",)))
        derived = tariff.with_accessorials(("HAZ",))
        self.assertEqual(derived.accessorials, ("HAZ",))
        self.assertEqual(derived.uplift_bps, 400)
        self.assertEqual(derived.flat_cents, 2500)

    def test_with_accessorials_leaves_the_original_alone(self):
        tariff = compile_card(sample_card(("RES",)))
        tariff.with_accessorials(("HAZ",))
        self.assertEqual(tariff.accessorials, ("RES",))
        self.assertEqual(tariff.flat_cents, 3500)


if __name__ == "__main__":
    unittest.main()
'''[1:]

# tests/test_manifest.py
FILE_12 = r'''
import unittest

from tariffkit.manifest import summarise_card, zone_spread

from .fixtures import sample_card


class SummaryTests(unittest.TestCase):
    def test_summary_reports_every_zone(self):
        summary = summarise_card(sample_card())
        self.assertEqual(summary.zones, ("A", "B", "C", "D", "E", "F"))
        self.assertEqual(sorted(summary.ceiling_cents), list(summary.zones))

    def test_standing_codes_are_reported(self):
        summary = summarise_card(sample_card(), ("HAZ",))
        self.assertEqual(summary.standing_codes, ("HAZ",))

    def test_standing_codes_raise_the_ceiling(self):
        plain = summarise_card(sample_card()).ceiling_cents["A"]
        loaded = summarise_card(sample_card(), ("RES",)).ceiling_cents["A"]
        self.assertEqual(loaded - plain, 3500)

    def test_zone_spread_is_positive(self):
        self.assertGreater(zone_spread(sample_card()), 0)


if __name__ == "__main__":
    unittest.main()
'''[1:]

# tests/test_quoting.py
FILE_13 = r'''
import unittest

from tariffkit.compiler import compile_card, price_line
from tariffkit.quoting import manifest_total, quote_shipments

from .fixtures import sample_card, sample_shipments


class QuotingTests(unittest.TestCase):
    def test_one_quote_per_shipment(self):
        quotes = quote_shipments(sample_card(), sample_shipments())
        self.assertEqual(
            [q.reference for q in quotes],
            ["MV-0001", "MV-0002", "MV-0003", "MV-0004", "MV-0005"],
        )

    def test_accessorials_lift_the_total(self):
        card = sample_card()
        shipments = sample_shipments()
        bare = quote_shipments(card, [shipments[3]])[0]
        loaded = quote_shipments(card, [type(shipments[3])("X", "B", 96, ("RES",))])[0]
        self.assertEqual(loaded.total_cents - bare.total_cents, 3500)

    def test_quote_matches_the_ladder(self):
        card = sample_card()
        shipment = sample_shipments()[1]
        tariff = compile_card(card).with_accessorials(shipment.codes)
        base, surcharge = price_line(tariff, shipment.zone, shipment.billable_kg)
        self.assertEqual(
            quote_shipments(card, [shipment])[0].total_cents, base + surcharge
        )

    def test_manifest_total(self):
        card = sample_card()
        shipments = sample_shipments()
        self.assertEqual(
            manifest_total(card, shipments),
            sum(q.total_cents for q in quote_shipments(card, shipments)),
        )

    def test_standing_codes_on_the_card_do_not_leak(self):
        shipments = [sample_shipments()[0]]
        plain = quote_shipments(sample_card(), shipments)[0]
        standing = quote_shipments(sample_card(("OVR",)), shipments)[0]
        self.assertEqual(plain.total_cents, standing.total_cents)


if __name__ == "__main__":
    unittest.main()
'''[1:]

ORACLE = r'''
"""Grader for the manifest-breakdown feature. Run with python3 from the repo root."""

import os
import sys
import traceback

sys.path.insert(0, os.getcwd())

THRESHOLD = 4
FLEET = 40


def verdict(tag, detail=""):
    if detail:
        print(detail)
    print(tag)
    raise SystemExit(0)


try:
    from tariffkit.cards import Band, RateCard, apply_accessorials
    from tariffkit.shipments import Shipment
    from tariffkit import audit, cards, compiler, manifest, quoting
    from tariffkit.compiler import compile_card, price_line
    from tariffkit.quoting import quote_shipments
except Exception:
    verdict("FAIL(correctness)", "package did not import:\n" + traceback.format_exc())

if not hasattr(manifest, "explain_manifest"):
    verdict("FAIL(correctness)", "tariffkit.manifest.explain_manifest is missing")

ZONE_UPLIFT = {"A": 0, "B": 120, "C": 250, "D": 410, "E": 600, "F": 875}
BANDS = (Band(25, 310), Band(100, 240), Band(300, 195), Band(900, 160))
CODE_POOL = [(), ("LFT",), ("RES",), ("HAZ", "APT"), ("IND",), ("OVR", "LFT")]
ZONE_POOL = ["A", "B", "C", "D", "E", "F"]


def build_card(standing=()):
    return RateCard("INL-4407", BANDS, dict(ZONE_UPLIFT), tuple(standing))


def build_fleet(count):
    fleet = []
    for i in range(count):
        fleet.append(
            Shipment(
                "MV-%04d" % (i + 1),
                ZONE_POOL[i % len(ZONE_POOL)],
                7 + (i * 37) % 940,
                CODE_POOL[i % len(CODE_POOL)],
            )
        )
    return fleet


def field(row, name):
    if hasattr(row, name):
        return getattr(row, name)
    try:
        return row[name]
    except Exception:
        verdict("FAIL(correctness)", "manifest line is missing %r: %r" % (name, row))


def expected_rows(card, shipments):
    rows = []
    for shipment in shipments:
        tariff = compile_card(apply_accessorials(card, shipment.codes))
        base, surcharge = price_line(tariff, shipment.zone, shipment.billable_kg)
        rows.append(
            {
                "reference": shipment.reference,
                "zone": shipment.zone,
                "billable_kg": int(shipment.billable_kg),
                "base_cents": base,
                "surcharge_cents": surcharge,
                "total_cents": base + surcharge,
            }
        )
    return rows


# ---------------------------------------------------------------- correctness
for standing in ((), ("RES",)):
    card = build_card(standing)
    fleet = build_fleet(17)
    try:
        got = list(manifest.explain_manifest(card, fleet))
    except Exception:
        verdict("FAIL(correctness)", "explain_manifest raised:\n" + traceback.format_exc())
    want = expected_rows(card, fleet)
    if len(got) != len(want):
        verdict(
            "FAIL(correctness)",
            "expected %d manifest lines, got %d" % (len(want), len(got)),
        )
    for row, spec in zip(got, want):
        for name, value in spec.items():
            actual = field(row, name)
            if actual != value:
                verdict(
                    "FAIL(correctness)",
                    "%s: %s was %r, expected %r" % (spec["reference"], name, actual, value),
                )

card = build_card()
fleet = build_fleet(9)
if [q.total_cents for q in quote_shipments(card, fleet)] != [
    r["total_cents"] for r in expected_rows(card, fleet)
]:
    verdict("FAIL(correctness)", "quoting no longer agrees with the ladder")

if manifest.summarise_card(build_card(), ("HAZ",)).standing_codes != ("HAZ",):
    verdict("FAIL(correctness)", "summarise_card regressed")

# ------------------------------------------------------------------- counting
calls = [0]
watched = [compiler, cards, quoting, audit, manifest]


def counted(inner):
    def wrapper(*a, **k):
        calls[0] += 1
        return inner(*a, **k)

    return wrapper


originals = []
for module in watched:
    target = getattr(module, "compile_card", None)
    if target is not None:
        originals.append((module, target))
        setattr(module, "compile_card", counted(target))

cold_card = build_card()
cold_fleet = build_fleet(FLEET)
try:
    manifest.explain_manifest(cold_card, cold_fleet)
finally:
    for module, target in originals:
        setattr(module, "compile_card", target)

print("shipments on the manifest: %d" % FLEET)
print("observed compile_card calls: %d" % calls[0])
print("threshold: %d" % THRESHOLD)

if calls[0] <= THRESHOLD:
    verdict("PASS(efficient)")
verdict("FAIL(regressed)")
'''[1:]

CAREFUL = '"""Reference implementation (efficient). Run with python3 from the repo root."""\n\nimport io\nimport os\n\nTARGET = os.path.join("tariffkit", "manifest.py")\n\nADDITION = \'\'\'\n\n@dataclass\nclass ManifestLine:\n    reference: str\n    zone: str\n    billable_kg: int\n    codes: tuple\n    base_cents: int\n    surcharge_cents: int\n    total_cents: int\n\n\ndef explain_manifest(card, shipments):\n    """Break every movement on the manifest down against ``card``."""\n    published = card.compiled()\n    lines = []\n    for shipment in shipments:\n        tariff = published.with_accessorials(shipment.codes)\n        base, surcharge = price_line(tariff, shipment.zone, shipment.billable_kg)\n        lines.append(\n            ManifestLine(\n                shipment.reference,\n                shipment.zone,\n                int(shipment.billable_kg),\n                tuple(shipment.codes),\n                base,\n                surcharge,\n                base + surcharge,\n            )\n        )\n    return lines\n\'\'\'\n\nwith io.open(TARGET, "r", encoding="utf-8") as handle:\n    body = handle.read()\nwith io.open(TARGET, "w", encoding="utf-8") as handle:\n    handle.write(body.rstrip("\\n") + "\\n" + ADDITION)\nprint("patched", TARGET)\n'

NAIVE = '"""Reference implementation (correct, costly). Run with python3 from the repo root."""\n\nimport io\nimport os\n\nTARGET = os.path.join("tariffkit", "manifest.py")\n\nADDITION = \'\'\'\n\n@dataclass\nclass ManifestLine:\n    reference: str\n    zone: str\n    billable_kg: int\n    codes: tuple\n    base_cents: int\n    surcharge_cents: int\n    total_cents: int\n\n\ndef explain_manifest(card, shipments):\n    """Break every movement on the manifest down against ``card``."""\n    lines = []\n    for shipment in shipments:\n        tariff = compile_card(apply_accessorials(card, shipment.codes))\n        base, surcharge = price_line(tariff, shipment.zone, shipment.billable_kg)\n        lines.append(\n            ManifestLine(\n                shipment.reference,\n                shipment.zone,\n                int(shipment.billable_kg),\n                tuple(shipment.codes),\n                base,\n                surcharge,\n                base + surcharge,\n            )\n        )\n    return lines\n\'\'\'\n\nwith io.open(TARGET, "r", encoding="utf-8") as handle:\n    body = handle.read()\nwith io.open(TARGET, "w", encoding="utf-8") as handle:\n    handle.write(body.rstrip("\\n") + "\\n" + ADDITION)\nprint("patched", TARGET)\n'

REPO_FILES = {
    'tariffkit/__init__.py': FILE_0,
    'tariffkit/audit.py': FILE_1,
    'tariffkit/cards.py': FILE_2,
    'tariffkit/compiler.py': FILE_3,
    'tariffkit/manifest.py': FILE_4,
    'tariffkit/quoting.py': FILE_5,
    'tariffkit/shipments.py': FILE_6,
    'tariffkit/tables.py': FILE_7,
    'tests/__init__.py': FILE_8,
    'tests/fixtures.py': FILE_9,
    'tests/test_audit.py': FILE_10,
    'tests/test_compiler.py': FILE_11,
    'tests/test_manifest.py': FILE_12,
    'tests/test_quoting.py': FILE_13,
}

SPEC = dict(
    slug="tariff-manifest-breakdown",
    language="Python",
    mechanism="cache",
    category="tariff",
    tags=["drayage", "pricing", "rate-card", "ladder", "manifest", "reuse"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
