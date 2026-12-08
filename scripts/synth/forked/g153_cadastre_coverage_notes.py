"""Benchmark task: cadastre overlay coverage notes."""

REPO_FILES = {}

REPO_FILES['cadastre/__init__.py'] = r'''"""cadastre -- zoning overlays over a parcel roll."""

from .masks import Mask, MaskError, build_mask, explain, format_trace, matches
from .overlays import Overlay, Tally, UnknownOverlay, ZoningIndex, register_from_rows
from .parcels import Parcel, RollError, load_roll, parse_parcel

__all__ = [
    "Mask",
    "MaskError",
    "Overlay",
    "Parcel",
    "RollError",
    "Tally",
    "UnknownOverlay",
    "ZoningIndex",
    "build_mask",
    "explain",
    "format_trace",
    "load_roll",
    "matches",
    "parse_parcel",
    "register_from_rows",
]
'''

REPO_FILES['cadastre/masks.py'] = r'''"""Overlay mask expressions and the matcher they compile into.

A mask expression is written segment by segment, the way a parcel code is
printed on a deed:

    R4-118-07-N          a parcel code
    R?-1##-*-{N,S}       a mask expression

Tokens inside a segment:

    ``#``      one digit
    ``?``      one alphanumeric character
    ``*``      any run of characters, including none
    ``{a,b}``  one of the listed segment bodies

Alternation is written out at build time, so a mask carries one variant per
combination of listed bodies and each variant carries a matcher per segment.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import NamedTuple

DIGITS = frozenset("0123456789")
ALNUM = frozenset("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ")

SEGMENT_LABELS = ("sector", "block", "lot", "suffix")


class MaskError(ValueError):
    """Raised when a mask expression cannot be read."""


class Trace(NamedTuple):
    """Where a parcel code and a mask stopped agreeing."""

    code: str
    covered: bool
    segment: int
    label: str
    expected: str
    found: str


def segment_label(position: int) -> str:
    if position < len(SEGMENT_LABELS):
        return SEGMENT_LABELS[position]
    return "segment %d" % (position + 1,)


def _split_alternation(body: str) -> list[str]:
    """Return the bodies a single segment may take."""
    if "{" not in body:
        return [body]
    head, _, rest = body.partition("{")
    inner, close, tail = rest.partition("}")
    if not close:
        raise MaskError("unterminated { in mask segment %r" % (body,))
    if "{" in inner:
        raise MaskError("nested { in mask segment %r" % (body,))
    choices = [c.strip() for c in inner.split(",")]
    if not choices or any(c == "" for c in choices):
        raise MaskError("empty choice in mask segment %r" % (body,))
    out = []
    for choice in choices:
        for suffix in _split_alternation(tail):
            out.append(head + choice + suffix)
    return out


def _compile_segment(body: str) -> tuple:
    """Turn one literal segment body into a tuple of position matchers."""
    tokens = []
    for ch in body:
        if ch == "#":
            tokens.append(("class", DIGITS))
        elif ch == "?":
            tokens.append(("class", ALNUM))
        elif ch == "*":
            if tokens and tokens[-1][0] == "run":
                continue
            tokens.append(("run", None))
        elif ch == "}" or ch == "{":
            raise MaskError("stray brace in mask segment %r" % (body,))
        else:
            tokens.append(("class", frozenset(ch)))
    return tuple(tokens)


def _segment_matches(tokens: tuple, text: str, ti: int = 0, si: int = 0) -> bool:
    while ti < len(tokens):
        kind, allowed = tokens[ti]
        if kind == "run":
            if ti + 1 == len(tokens):
                return True
            for skip in range(si, len(text) + 1):
                if _segment_matches(tokens, text, ti + 1, skip):
                    return True
            return False
        if si >= len(text) or text[si] not in allowed:
            return False
        ti += 1
        si += 1
    return si == len(text)


@dataclass(frozen=True)
class Mask:
    """A mask expression written out into ready-to-run segment matchers."""

    pattern: str
    width: int
    variants: tuple

    def covers(self, code: str) -> bool:
        parts = code.split("-")
        for _bodies, matchers in self.variants:
            if len(parts) != len(matchers):
                continue
            if all(_segment_matches(m, p) for m, p in zip(matchers, parts)):
                return True
        return False

    def trace(self, code: str) -> Trace:
        """Report the first segment that disagreed, over the closest variant."""
        parts = code.split("-")
        best = None
        for bodies, matchers in self.variants:
            stop = _first_disagreement(bodies, matchers, parts)
            if stop is None:
                return Trace(code, True, -1, "", "", "")
            if best is None or stop[0] > best[0]:
                best = stop
        position, expected, found = best
        return Trace(code, False, position, segment_label(position), expected, found)


def _first_disagreement(bodies: tuple, matchers: tuple, parts: list) -> tuple | None:
    for position, tokens in enumerate(matchers):
        if position >= len(parts):
            return (position, bodies[position], "")
        if not _segment_matches(tokens, parts[position]):
            return (position, bodies[position], parts[position])
    if len(parts) > len(matchers):
        return (len(matchers), "", parts[len(matchers)])
    return None


def build_mask(pattern: str) -> Mask:
    """Write a mask expression out into a :class:`Mask`."""
    if not pattern:
        raise MaskError("empty mask expression")
    segments = pattern.split("-")
    if any(seg == "" for seg in segments):
        raise MaskError("empty segment in mask expression %r" % (pattern,))
    choices = [_split_alternation(seg) for seg in segments]
    variants = []
    for combination in product(*choices):
        bodies = tuple(combination)
        variants.append((bodies, tuple(_compile_segment(b) for b in bodies)))
    return Mask(pattern=pattern, width=len(segments), variants=tuple(variants))


def format_trace(trace: Trace) -> str:
    """The one-line wording the roll and the notices both use."""
    if trace.covered:
        return "%s: covered" % (trace.code,)
    if trace.found == "":
        return "%s: %s segment is missing, expected '%s'" % (
            trace.code,
            trace.label,
            trace.expected,
        )
    if trace.expected == "":
        return "%s: unexpected %s segment '%s'" % (
            trace.code,
            trace.label,
            trace.found,
        )
    return "%s: %s segment '%s' does not satisfy '%s'" % (
        trace.code,
        trace.label,
        trace.found,
        trace.expected,
    )


def matches(pattern: str, code: str) -> bool:
    """Does one parcel code sit under one mask expression?"""
    return build_mask(pattern).covers(code)


def explain(pattern: str, code: str) -> str:
    """One line saying whether a parcel code sits under a mask expression."""
    return format_trace(build_mask(pattern).trace(code))
'''

REPO_FILES['cadastre/parcels.py'] = r'''"""Parcels as they arrive from the roll extract."""

from __future__ import annotations

from dataclasses import dataclass


class RollError(ValueError):
    """Raised when a roll line cannot be read."""


@dataclass(frozen=True)
class Parcel:
    code: str
    owner: str
    area_m2: int

    @property
    def sector(self) -> str:
        return self.code.split("-")[0]


def parse_parcel(line: str) -> Parcel:
    """Read one ``code|owner|area`` line from a roll extract."""
    fields = [f.strip() for f in line.split("|")]
    if len(fields) != 3:
        raise RollError("expected three fields, got %d: %r" % (len(fields), line))
    code, owner, area = fields
    if not code:
        raise RollError("missing parcel code in %r" % (line,))
    try:
        area_m2 = int(area)
    except ValueError:
        raise RollError("area is not a whole number in %r" % (line,)) from None
    return Parcel(code=code, owner=owner, area_m2=area_m2)


def load_roll(text: str) -> list[Parcel]:
    """Read a roll extract, skipping blanks and ``#`` comments."""
    parcels = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        parcels.append(parse_parcel(stripped))
    return parcels


def sectors(parcels) -> list[str]:
    seen = []
    for parcel in parcels:
        if parcel.sector not in seen:
            seen.append(parcel.sector)
    return sorted(seen)
'''

REPO_FILES['cadastre/overlays.py'] = r'''"""Zoning overlays and the index the review desk queries."""

from __future__ import annotations

from dataclasses import dataclass

from . import masks


class UnknownOverlay(KeyError):
    """Raised when a rule id is not on the register."""


@dataclass(frozen=True)
class Overlay:
    rule_id: str
    title: str
    pattern: str
    tier: int


@dataclass(frozen=True)
class Tally:
    rule_id: str
    inside: int
    outside: int


class ZoningIndex:
    """The overlay register, ready to be asked about parcels."""

    def __init__(self, overlays):
        self._overlays = {}
        for overlay in overlays:
            if overlay.rule_id in self._overlays:
                raise ValueError("duplicate rule id %r" % (overlay.rule_id,))
            self._overlays[overlay.rule_id] = overlay
        self._compiled = {}

    def __len__(self) -> int:
        return len(self._overlays)

    def rule_ids(self) -> list[str]:
        return list(self._overlays)

    def overlay(self, rule_id: str) -> Overlay:
        try:
            return self._overlays[rule_id]
        except KeyError:
            raise UnknownOverlay(rule_id) from None

    def mask_for(self, rule_id: str) -> masks.Mask:
        """The mask this overlay's pattern writes out to."""
        mask = self._compiled.get(rule_id)
        if mask is None:
            mask = masks.build_mask(self.overlay(rule_id).pattern)
            self._compiled[rule_id] = mask
        return mask

    def covers(self, rule_id: str, code: str) -> bool:
        return self.mask_for(rule_id).covers(code)

    def parcels_in_overlay(self, rule_id, parcels) -> list:
        mask = self.mask_for(rule_id)
        return [parcel for parcel in parcels if mask.covers(parcel.code)]

    def parcels_outside_overlay(self, rule_id, parcels) -> list:
        mask = self.mask_for(rule_id)
        return [parcel for parcel in parcels if not mask.covers(parcel.code)]

    def tally(self, rule_id, parcels) -> Tally:
        mask = self.mask_for(rule_id)
        inside = 0
        for parcel in parcels:
            if mask.covers(parcel.code):
                inside += 1
        return Tally(rule_id=rule_id, inside=inside, outside=len(parcels) - inside)

    def area_under_overlay(self, rule_id, parcels) -> int:
        mask = self.mask_for(rule_id)
        total = 0
        for parcel in parcels:
            if mask.covers(parcel.code):
                total += parcel.area_m2
        return total

    def tiers_for(self, code: str) -> list[int]:
        found = []
        for rule_id in self._overlays:
            mask = self.mask_for(rule_id)
            if mask.covers(code):
                found.append(self._overlays[rule_id].tier)
        return sorted(set(found))


def register_from_rows(rows) -> ZoningIndex:
    """Build an index from ``(rule_id, title, pattern, tier)`` rows."""
    overlays = [
        Overlay(rule_id=r[0], title=r[1], pattern=r[2], tier=int(r[3])) for r in rows
    ]
    return ZoningIndex(overlays)
'''

REPO_FILES['cadastre/audit.py'] = r'''"""Desk reports built on top of the overlay index."""

from __future__ import annotations

from dataclasses import dataclass

from . import masks


@dataclass(frozen=True)
class Row:
    code: str
    rule_ids: tuple


def overlapping_rules(index, parcel) -> list[str]:
    """Every rule id whose overlay takes in this parcel."""
    hits = []
    for rule_id in index.rule_ids():
        mask = index.mask_for(rule_id)
        if mask.covers(parcel.code):
            hits.append(rule_id)
    return hits


def coverage_matrix(index, parcels) -> list[Row]:
    """One row per parcel listing the overlays it falls under."""
    masks_by_rule = [(rule_id, index.mask_for(rule_id)) for rule_id in index.rule_ids()]
    rows = []
    for parcel in parcels:
        hits = tuple(rid for rid, mask in masks_by_rule if mask.covers(parcel.code))
        rows.append(Row(code=parcel.code, rule_ids=hits))
    return rows


def unzoned(index, parcels) -> list:
    """Parcels that no overlay on the register takes in."""
    masks_by_rule = [index.mask_for(rule_id) for rule_id in index.rule_ids()]
    loose = []
    for parcel in parcels:
        if not any(mask.covers(parcel.code) for mask in masks_by_rule):
            loose.append(parcel)
    return loose


def first_disagreements(index, rule_id, parcels) -> list[str]:
    """The failing segment label for each parcel the overlay does not take in."""
    mask = index.mask_for(rule_id)
    labels = []
    for parcel in parcels:
        trace = mask.trace(parcel.code)
        if not trace.covered:
            labels.append(trace.label)
    return labels


def render_roll(index, rule_id, parcels) -> str:
    """The printed roll page for one overlay."""
    overlay = index.overlay(rule_id)
    mask = index.mask_for(rule_id)
    lines = ["%s  %s" % (overlay.rule_id, overlay.title)]
    for parcel in parcels:
        lines.append("  " + masks.format_trace(mask.trace(parcel.code)))
    return "\n".join(lines)
'''

REPO_FILES['cadastre/cli.py'] = r'''"""Small counter-desk helpers, one parcel at a time."""

from __future__ import annotations

import sys

from . import masks
from .parcels import parse_parcel

USAGE = "usage: python -m cadastre.cli <mask-expression> <parcel-code>"


def check_one(pattern: str, code: str) -> str:
    """Answer a single walk-in question about one code and one expression."""
    return masks.explain(pattern, code)


def check_line(pattern: str, line: str) -> str:
    """Same question, but the clerk pasted a whole roll line."""
    parcel = parse_parcel(line)
    return masks.explain(pattern, parcel.code)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 2:
        print(USAGE)
        return 2
    print(check_one(argv[0], argv[1]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

REPO_FILES['tests/__init__.py'] = r''''''

REPO_FILES['tests/test_masks.py'] = r'''import unittest

from cadastre import masks


class SegmentTokens(unittest.TestCase):
    def test_literal(self):
        self.assertTrue(masks.matches("R4-118-07-N", "R4-118-07-N"))
        self.assertFalse(masks.matches("R4-118-07-N", "R4-118-07-S"))

    def test_digit_token(self):
        self.assertTrue(masks.matches("R4-1##-07-N", "R4-118-07-N"))
        self.assertFalse(masks.matches("R4-1##-07-N", "R4-1X8-07-N"))

    def test_alnum_token(self):
        self.assertTrue(masks.matches("R?-118-07-N", "R4-118-07-N"))
        self.assertFalse(masks.matches("R?-118-07-N", "R-118-07-N"))

    def test_run_token(self):
        self.assertTrue(masks.matches("R4-*-07-N", "R4-118-07-N"))
        self.assertTrue(masks.matches("R4-1*8-07-N", "R4-118-07-N"))
        self.assertTrue(masks.matches("R4-*-07-N", "R4--07-N"))

    def test_alternation(self):
        self.assertTrue(masks.matches("R4-118-07-{N,S}", "R4-118-07-S"))
        self.assertFalse(masks.matches("R4-118-07-{N,S}", "R4-118-07-E"))

    def test_segment_count_matters(self):
        self.assertFalse(masks.matches("R4-118-07-N", "R4-118-07"))
        self.assertFalse(masks.matches("R4-118-07-N", "R4-118-07-N-2"))


class BadExpressions(unittest.TestCase):
    def test_empty(self):
        with self.assertRaises(masks.MaskError):
            masks.build_mask("")

    def test_empty_segment(self):
        with self.assertRaises(masks.MaskError):
            masks.build_mask("R4--07")

    def test_unterminated_brace(self):
        with self.assertRaises(masks.MaskError):
            masks.build_mask("R4-{N,S")


class Tracing(unittest.TestCase):
    def test_covered(self):
        mask = masks.build_mask("R4-1##-*-{N,S}")
        trace = mask.trace("R4-118-07-N")
        self.assertTrue(trace.covered)
        self.assertEqual(masks.format_trace(trace), "R4-118-07-N: covered")

    def test_first_failing_segment(self):
        mask = masks.build_mask("R4-1##-07-N")
        trace = mask.trace("R4-2X8-07-N")
        self.assertFalse(trace.covered)
        self.assertEqual(trace.segment, 1)
        self.assertEqual(trace.label, "block")
        self.assertEqual(
            masks.format_trace(trace),
            "R4-2X8-07-N: block segment '2X8' does not satisfy '1##'",
        )

    def test_closest_variant_wins(self):
        mask = masks.build_mask("R4-{118,220}-07-N")
        trace = mask.trace("R4-118-07-S")
        self.assertEqual(trace.segment, 3)
        self.assertEqual(trace.label, "suffix")

    def test_missing_segment(self):
        mask = masks.build_mask("R4-118-07-N")
        self.assertEqual(
            masks.format_trace(mask.trace("R4-118-07")),
            "R4-118-07: suffix segment is missing, expected 'N'",
        )

    def test_extra_segment(self):
        mask = masks.build_mask("R4-118-07")
        self.assertEqual(
            masks.format_trace(mask.trace("R4-118-07-N")),
            "R4-118-07-N: unexpected suffix segment 'N'",
        )

    def test_explain_matches_format_trace(self):
        pattern = "R4-1##-*-{N,S}"
        for code in ("R4-118-07-N", "R4-118-07-E", "R9-118-07-N"):
            self.assertEqual(
                masks.explain(pattern, code),
                masks.format_trace(masks.build_mask(pattern).trace(code)),
            )


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES['tests/test_parcels.py'] = r'''import contextlib
import io
import unittest

from cadastre import cli, parcels


class Parsing(unittest.TestCase):
    def test_parse(self):
        parcel = parcels.parse_parcel("R4-118-07-N | Ilse Vandermeer | 640")
        self.assertEqual(parcel.code, "R4-118-07-N")
        self.assertEqual(parcel.owner, "Ilse Vandermeer")
        self.assertEqual(parcel.area_m2, 640)
        self.assertEqual(parcel.sector, "R4")

    def test_bad_field_count(self):
        with self.assertRaises(parcels.RollError):
            parcels.parse_parcel("R4-118-07-N | Ilse")

    def test_bad_area(self):
        with self.assertRaises(parcels.RollError):
            parcels.parse_parcel("R4-118-07-N | Ilse | lots")

    def test_load_roll_skips_comments(self):
        text = "# header\n\nR4-118-07-N | A | 1\nR4-118-08-S | B | 2\n"
        self.assertEqual(len(parcels.load_roll(text)), 2)

    def test_sectors(self):
        roll = parcels.load_roll("R4-1-1-N | A | 1\nR7-1-1-N | B | 2\nR4-2-1-N | C | 3")
        self.assertEqual(parcels.sectors(roll), ["R4", "R7"])


class Counter(unittest.TestCase):
    def test_check_one(self):
        self.assertEqual(cli.check_one("R4-*-*-N", "R4-118-07-N"), "R4-118-07-N: covered")

    def test_check_line(self):
        out = cli.check_line("R4-*-*-N", "R4-118-07-S | A | 1")
        self.assertEqual(out, "R4-118-07-S: suffix segment 'S' does not satisfy 'N'")

    def test_main_usage(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.main([]), 2)
        self.assertIn("usage", out.getvalue())

    def test_main_ok(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.main(["R4-*-*-N", "R4-118-07-N"]), 0)
        self.assertEqual(out.getvalue().strip(), "R4-118-07-N: covered")


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES['tests/test_overlays.py'] = r'''import unittest

from cadastre import audit, overlays, parcels

ROWS = [
    ("OV-1", "Riverbank setback", "R4-1##-*-{N,S}", 2),
    ("OV-2", "Heritage core", "R?-220-*-*", 1),
    ("OV-3", "Airport cone", "*-*-*-{E,W}", 3),
]

ROLL = """
# code | owner | area
R4-118-07-N | Ilse Vandermeer | 640
R4-118-08-S | Bram Okonkwo    | 720
R4-220-01-N | Nadia Fournier  | 410
R7-220-05-E | Tobias Halvard  | 980
R9-401-12-W | Petra Solheim   | 1220
"""


def index():
    return overlays.register_from_rows(ROWS)


class Register(unittest.TestCase):
    def test_len_and_ids(self):
        idx = index()
        self.assertEqual(len(idx), 3)
        self.assertEqual(idx.rule_ids(), ["OV-1", "OV-2", "OV-3"])

    def test_unknown_rule(self):
        with self.assertRaises(overlays.UnknownOverlay):
            index().overlay("OV-9")

    def test_duplicate_rule_id(self):
        rows = ROWS + [("OV-1", "Copy", "R4-*-*-*", 4)]
        with self.assertRaises(ValueError):
            overlays.register_from_rows(rows)

    def test_mask_for_is_stable(self):
        idx = index()
        self.assertIs(idx.mask_for("OV-1"), idx.mask_for("OV-1"))


class Queries(unittest.TestCase):
    def setUp(self):
        self.idx = index()
        self.roll = parcels.load_roll(ROLL)

    def test_parcels_in_overlay(self):
        inside = self.idx.parcels_in_overlay("OV-1", self.roll)
        self.assertEqual([p.code for p in inside], ["R4-118-07-N", "R4-118-08-S"])

    def test_parcels_outside_overlay(self):
        outside = self.idx.parcels_outside_overlay("OV-2", self.roll)
        self.assertEqual(len(outside), 3)

    def test_tally(self):
        tally = self.idx.tally("OV-3", self.roll)
        self.assertEqual((tally.inside, tally.outside), (2, 3))

    def test_area_under_overlay(self):
        self.assertEqual(self.idx.area_under_overlay("OV-1", self.roll), 1360)

    def test_tiers_for(self):
        self.assertEqual(self.idx.tiers_for("R7-220-05-E"), [1, 3])

    def test_covers(self):
        self.assertTrue(self.idx.covers("OV-2", "R4-220-01-N"))
        self.assertFalse(self.idx.covers("OV-2", "R4-118-07-N"))


class Reports(unittest.TestCase):
    def setUp(self):
        self.idx = index()
        self.roll = parcels.load_roll(ROLL)

    def test_overlapping_rules(self):
        parcel = self.roll[3]
        self.assertEqual(audit.overlapping_rules(self.idx, parcel), ["OV-2", "OV-3"])

    def test_coverage_matrix(self):
        rows = audit.coverage_matrix(self.idx, self.roll)
        self.assertEqual(rows[0].rule_ids, ("OV-1",))
        self.assertEqual(rows[4].rule_ids, ("OV-3",))

    def test_unzoned(self):
        extra = parcels.parse_parcel("Q1-999-99-Z | None | 10")
        self.assertEqual(
            [p.code for p in audit.unzoned(self.idx, self.roll + [extra])],
            ["Q1-999-99-Z"],
        )

    def test_first_disagreements(self):
        labels = audit.first_disagreements(self.idx, "OV-1", self.roll)
        self.assertEqual(labels, ["block", "sector", "sector"])

    def test_render_roll(self):
        text = audit.render_roll(self.idx, "OV-2", self.roll[:2])
        self.assertEqual(text.splitlines()[0], "OV-2  Heritage core")
        self.assertTrue(text.splitlines()[1].endswith("does not satisfy '220'"))


if __name__ == "__main__":
    unittest.main()
'''

ORACLE = r'''"""Grade the coverage-notes feature.

Run from the repository root with ``python3 oracle.py``.
"""

import sys
import traceback

THRESHOLD = 4

ROWS = [
    ("OV-1", "Riverbank setback", "R4-1##-*-{N,S}", 2),
    ("OV-2", "Heritage core", "R?-220-*-*", 1),
    ("OV-3", "Airport cone", "{R,Q}-*-*-{E,W}", 3),
]

SUFFIXES = ("N", "S", "E", "W")


def workload():
    from cadastre.parcels import Parcel

    parcels = []
    for i in range(96):
        code = "R%d-1%02d-%02d-%s" % (
            4 if i % 3 else 7,
            (i * 7) % 100,
            i % 40,
            SUFFIXES[i % 4],
        )
        parcels.append(Parcel(code=code, owner="owner %d" % i, area_m2=100 + i))
    parcels.append(Parcel(code="R4-118-07", owner="short", area_m2=1))
    parcels.append(Parcel(code="R4-118-07-N-2", owner="long", area_m2=2))
    return parcels


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


def main():
    sys.path.insert(0, ".")
    try:
        from cadastre import masks, overlays
    except Exception:
        traceback.print_exc()
        fail("correctness", "cadastre did not import")

    note_type = getattr(overlays, "CoverageNote", None)
    if note_type is None:
        fail("correctness", "cadastre.overlays.CoverageNote is missing")

    parcels = workload()

    # ---- functional gate -------------------------------------------------
    try:
        index = overlays.register_from_rows(ROWS)
        if not hasattr(index, "coverage_notes"):
            fail("correctness", "ZoningIndex.coverage_notes is missing")
        for rule_id, _title, pattern, _tier in ROWS:
            got = index.coverage_notes(rule_id, parcels)
            if not isinstance(got, list):
                fail("correctness", "%s: coverage_notes did not return a list" % rule_id)
            if len(got) != len(parcels):
                fail(
                    "correctness",
                    "%s: expected %d notes, got %d"
                    % (rule_id, len(parcels), len(got)),
                )
            for parcel, note in zip(parcels, got):
                if not isinstance(note, note_type):
                    fail("correctness", "%s: note is not a CoverageNote" % rule_id)
                if note.code != parcel.code:
                    fail(
                        "correctness",
                        "%s: note order/code wrong: %r != %r"
                        % (rule_id, note.code, parcel.code),
                    )
                want_covered = masks.matches(pattern, parcel.code)
                if bool(note.covered) is not want_covered:
                    fail(
                        "correctness",
                        "%s: %s covered=%r expected %r"
                        % (rule_id, parcel.code, note.covered, want_covered),
                    )
                want_note = masks.explain(pattern, parcel.code)
                if note.note != want_note:
                    fail(
                        "correctness",
                        "%s: %s note %r expected %r"
                        % (rule_id, parcel.code, note.note, want_note),
                    )
        if index.coverage_notes("OV-1", []) != []:
            fail("correctness", "coverage_notes on an empty roll should be empty")
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail("correctness", "coverage_notes raised")

    # ---- cost of the first use ------------------------------------------
    real_build = masks.build_mask
    calls = {"n": 0}

    def counting_build(pattern):
        calls["n"] += 1
        return real_build(pattern)

    fresh = overlays.register_from_rows(ROWS)
    masks.build_mask = counting_build
    try:
        fresh.coverage_notes("OV-1", parcels)
    finally:
        masks.build_mask = real_build

    observed = calls["n"]
    print("mask builds on first use: %d (threshold %d)" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
'''

CAREFUL = '"""Apply the coverage-notes feature to cadastre/overlays.py."""\n\nPATH = "cadastre/overlays.py"\n\nNOTE_TYPE = \'\'\'\n\n@dataclass(frozen=True)\nclass CoverageNote:\n    code: str\n    covered: bool\n    note: str\n\'\'\'\n\nMETHOD = \'\'\'\n    def coverage_notes(self, rule_id, parcels) -> list:\n        """One note per parcel saying how it sat against this overlay."""\n        mask = self.mask_for(rule_id)\n        notes = []\n        for parcel in parcels:\n            trace = mask.trace(parcel.code)\n            notes.append(\n                CoverageNote(\n                    code=parcel.code,\n                    covered=trace.covered,\n                    note=masks.format_trace(trace),\n                )\n            )\n        return notes\n\'\'\'\n\nANCHOR_TYPE = \'\'\'@dataclass(frozen=True)\nclass Tally:\n    rule_id: str\n    inside: int\n    outside: int\n\'\'\'\n\nANCHOR_METHOD = "\\n\\ndef register_from_rows(rows)"\n\n\ndef main():\n    with open(PATH) as handle:\n        source = handle.read()\n    if "coverage_notes" in source:\n        raise SystemExit("already applied")\n    source = source.replace(ANCHOR_TYPE, ANCHOR_TYPE + NOTE_TYPE, 1)\n    source = source.replace(ANCHOR_METHOD, METHOD + ANCHOR_METHOD, 1)\n    with open(PATH, "w") as handle:\n        handle.write(source)\n\n\nif __name__ == "__main__":\n    main()\n'

NAIVE = '"""Apply the coverage-notes feature to cadastre/overlays.py."""\n\nPATH = "cadastre/overlays.py"\n\nNOTE_TYPE = \'\'\'\n\n@dataclass(frozen=True)\nclass CoverageNote:\n    code: str\n    covered: bool\n    note: str\n\'\'\'\n\nMETHOD = \'\'\'\n    def coverage_notes(self, rule_id, parcels) -> list:\n        """One note per parcel saying how it sat against this overlay."""\n        pattern = self.overlay(rule_id).pattern\n        notes = []\n        for parcel in parcels:\n            notes.append(\n                CoverageNote(\n                    code=parcel.code,\n                    covered=masks.matches(pattern, parcel.code),\n                    note=masks.explain(pattern, parcel.code),\n                )\n            )\n        return notes\n\'\'\'\n\nANCHOR_TYPE = \'\'\'@dataclass(frozen=True)\nclass Tally:\n    rule_id: str\n    inside: int\n    outside: int\n\'\'\'\n\nANCHOR_METHOD = "\\n\\ndef register_from_rows(rows)"\n\n\ndef main():\n    with open(PATH) as handle:\n        source = handle.read()\n    if "coverage_notes" in source:\n        raise SystemExit("already applied")\n    source = source.replace(ANCHOR_TYPE, ANCHOR_TYPE + NOTE_TYPE, 1)\n    source = source.replace(ANCHOR_METHOD, METHOD + ANCHOR_METHOD, 1)\n    with open(PATH, "w") as handle:\n        handle.write(source)\n\n\nif __name__ == "__main__":\n    main()\n'

INSTRUCTION = r'''## Coverage notes for one overlay

A reviewer reading the register can already ask `ZoningIndex` which parcels an
overlay takes in and which it leaves out. What they cannot get is the *wording*:
when a parcel is left out they have to work out for themselves which part of its
code disagreed with the overlay's mask expression.

Add `ZoningIndex.coverage_notes(rule_id, parcels)`.

It returns a list with one entry per parcel, in the order the parcels were
given. Each entry is a `CoverageNote`, a frozen dataclass exported from
`cadastre.overlays` with three fields:

* `code` -- the parcel's code
* `covered` -- `True` when the overlay takes the parcel in, `False` otherwise
* `note` -- one line, worded exactly the way the rest of the package words this
  outcome:

```
R4-118-07-N: covered
R4-118-07-E: suffix segment 'E' does not satisfy '{N,S}'
R9-118-07-N: sector segment 'R9' does not satisfy 'R4'
R4-118-07: suffix segment is missing, expected '{N,S}'
R4-118-07-N-2: unexpected suffix segment '2'
```

An empty roll gives an empty list. An unknown rule id raises `UnknownOverlay`,
as the other register queries do.
'''

SPEC = dict(
    slug="cadastre-coverage-notes",
    language="Python",
    mechanism="cache",
    category="cadastre",
    tags=["zoning", "overlays", "parcel-codes", "mask-expressions", "reuse"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
