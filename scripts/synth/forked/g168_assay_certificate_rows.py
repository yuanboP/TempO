"""Benchmark task: assay-certificate-rows."""

# ---------------------------------------------------------------- repo files

CODES_PY = '''
"""Canonical forms for analyte codes.

Codes arrive from half a dozen instruments and none of them agree on
punctuation, capitalisation or whether the unit is glued onto the end.
"""

import re

_PUNCT = re.compile(r"[^A-Za-z0-9]+")

_UNIT_SUFFIXES = ("PPM", "PPB", "PCT", "GPT", "OZT")

_SYNONYMS = {
    "IRON": "FE",
    "GOLD": "AU",
    "SILVER": "AG",
    "COPPER": "CU",
    "LEAD": "PB",
    "ZINC": "ZN",
    "NICKEL": "NI",
    "COBALT": "CO",
    "ARSENIC": "AS",
    "SULPHUR": "S",
    "SULFUR": "S",
    "TOTALCARBON": "CTOT",
}


def canonical_code(code):
    """Fold an analyte code to the form the layout keys on."""
    text = _PUNCT.sub("", str(code)).upper()
    for suffix in _UNIT_SUFFIXES:
        if text.endswith(suffix) and len(text) > len(suffix):
            text = text[: -len(suffix)]
            break
    return _SYNONYMS.get(text, text)


def spelled_like(left, right):
    """True when two codes name the same analyte."""
    return canonical_code(left) == canonical_code(right)
'''


LAYOUT_PY = '''
"""Channel layouts: the ordered shape of a batch of readings."""

from dataclasses import dataclass, field

from .codes import canonical_code


class UnknownChannel(KeyError):
    """A code that the layout does not carry."""

    def __str__(self):
        return str(self.args[0]) if self.args else ""


@dataclass(frozen=True)
class Channel:
    """One analyte column of a batch."""

    code: str
    unit: str
    factor: float = 1.0
    decimals: int = 2
    aliases: tuple = ()

    def label(self):
        return "%s (%s)" % (self.code, self.unit)


class Layout:
    """An ordered set of channels shared by every reading in a batch."""

    def __init__(self, channels, name="layout"):
        self.channels = tuple(channels)
        self.name = name

    def __len__(self):
        return len(self.channels)

    def __repr__(self):
        return "Layout(%r, %d channels)" % (self.name, len(self.channels))

    def ordinals(self):
        """Position of every channel, keyed by canonical code and alias."""
        table = {}
        for pos, channel in enumerate(self.channels):
            table[canonical_code(channel.code)] = pos
            for alias in channel.aliases:
                table.setdefault(canonical_code(alias), pos)
        return table

    def position_of(self, code):
        """Position of the channel named by ``code``."""
        try:
            return self.ordinals()[canonical_code(code)]
        except KeyError:
            raise UnknownChannel(code) from None

    def channel_for(self, code):
        """The channel named by ``code``."""
        return self.channels[self.position_of(code)]

    def codes(self):
        return [channel.code for channel in self.channels]

    def with_channel(self, channel):
        return Layout(self.channels + (channel,), self.name)
'''


READINGS_PY = '''
"""Readings: one instrument result row, aligned to a layout."""

from dataclasses import dataclass

from .codes import canonical_code
from .layout import UnknownChannel


@dataclass(frozen=True)
class Reading:
    """Stored values for one sample, positioned by the batch layout."""

    sample_id: str
    values: tuple

    def value_at(self, position):
        return self.values[position]


def parse_batch(layout, records):
    """Build readings from loosely-keyed instrument records."""
    ordinals = layout.ordinals()
    width = len(layout)
    readings = []
    for record in records:
        values = [None] * width
        for key, raw in record.items():
            if key == "sample":
                continue
            position = ordinals.get(canonical_code(key))
            if position is None:
                raise UnknownChannel(key)
            values[position] = raw
        readings.append(Reading(record["sample"], tuple(values)))
    return readings


def restrict(layout, readings, codes):
    """Project readings onto a narrower layout built from ``codes``."""
    ordinals = layout.ordinals()
    keep = []
    for code in codes:
        position = ordinals.get(canonical_code(code))
        if position is None:
            raise UnknownChannel(code)
        keep.append(position)
    from .layout import Layout

    narrowed = Layout([layout.channels[p] for p in keep], layout.name)
    trimmed = [
        Reading(reading.sample_id, tuple(reading.values[p] for p in keep))
        for reading in readings
    ]
    return narrowed, trimmed
'''


PROFILES_PY = '''
"""Reporting profiles: which analytes a client wants on paper."""

from dataclasses import dataclass

from .layout import UnknownChannel


@dataclass(frozen=True)
class Profile:
    """A named list of analyte codes, spelled the client's way."""

    name: str
    codes: tuple

    def __len__(self):
        return len(self.codes)


def load_profile(name, codes):
    return Profile(name, tuple(codes))


def missing_codes(layout, profile):
    """Codes in the profile that the layout cannot supply."""
    absent = []
    for code in profile.codes:
        try:
            layout.position_of(code)
        except UnknownChannel:
            absent.append(code)
    return absent
'''


REPORTS_PY = '''
"""Report shapes built from a layout and a batch of readings."""

from .codes import canonical_code
from .layout import UnknownChannel


def _reported(value, channel):
    """Stored value converted into the channel's reporting form."""
    if value is None:
        return "n/d"
    scaled = value * channel.factor
    if channel.decimals == 0:
        return int(round(scaled))
    return round(scaled, channel.decimals)


def tabulate(layout, readings, codes):
    """A row of reported values per reading, in the order of ``codes``."""
    ordinals = layout.ordinals()
    positions = []
    for code in codes:
        position = ordinals.get(canonical_code(code))
        if position is None:
            raise UnknownChannel(code)
        positions.append(position)
    rows = []
    for reading in readings:
        rows.append(
            tuple(
                _reported(reading.values[p], layout.channels[p])
                for p in positions
            )
        )
    return rows


def headers(layout, codes):
    ordinals = layout.ordinals()
    out = []
    for code in codes:
        position = ordinals.get(canonical_code(code))
        if position is None:
            raise UnknownChannel(code)
        out.append(layout.channels[position].label())
    return out


def flag_exceedances(layout, readings, limits):
    """Sample ids whose stored values breach any ceiling in ``limits``."""
    ordinals = layout.ordinals()
    checks = []
    for code, ceiling in limits.items():
        position = ordinals.get(canonical_code(code))
        if position is None:
            raise UnknownChannel(code)
        checks.append((code, position, ceiling))
    flagged = []
    for reading in readings:
        hits = []
        for code, position, ceiling in checks:
            stored = reading.values[position]
            if stored is not None and stored > ceiling:
                hits.append(code)
        if hits:
            flagged.append((reading.sample_id, tuple(hits)))
    return flagged


def column_stats(layout, readings, code):
    """Count, minimum and maximum of one channel across the batch."""
    position = layout.ordinals().get(canonical_code(code))
    if position is None:
        raise UnknownChannel(code)
    seen = [r.values[position] for r in readings if r.values[position] is not None]
    if not seen:
        return {"count": 0, "min": None, "max": None}
    return {"count": len(seen), "min": min(seen), "max": max(seen)}
'''


INIT_PY = '''
"""assaylab -- batch handling for a minerals assay laboratory."""

from .codes import canonical_code, spelled_like
from .layout import Channel, Layout, UnknownChannel
from .profiles import Profile, load_profile, missing_codes
from .readings import Reading, parse_batch, restrict

__all__ = [
    "canonical_code",
    "spelled_like",
    "Channel",
    "Layout",
    "UnknownChannel",
    "Profile",
    "load_profile",
    "missing_codes",
    "Reading",
    "parse_batch",
    "restrict",
]
'''


FIXTURES_PY = '''
"""Shared fixtures for the test suite."""

from assaylab.layout import Channel, Layout


def demo_layout():
    return Layout(
        [
            Channel("Au_gpt", "g/t", 1.0, 2, ("gold",)),
            Channel("Ag_gpt", "g/t", 1.0, 1, ("silver",)),
            Channel("Cu_ppm", "ppm", 0.0001, 3, ("copper",)),
            Channel("Fe_ppm", "ppm", 0.0001, 2),
            Channel("As_ppm", "ppm", 1.0, 0),
            Channel("Zn_ppm", "ppm", 0.0001, 3),
            Channel("S_pct", "%", 1.0, 2),
            Channel("Pb_ppm", "ppm", 0.0001, 3),
        ],
        "demo",
    )
'''


TEST_CODES_PY = '''
import unittest

from assaylab.codes import canonical_code, spelled_like


class CanonicalCodeTests(unittest.TestCase):
    def test_punctuation_and_case_are_folded(self):
        self.assertEqual(canonical_code("au"), "AU")
        self.assertEqual(canonical_code("Cu-ppm"), "CU")

    def test_unit_suffix_is_dropped(self):
        self.assertEqual(canonical_code("Fe_ppm"), "FE")
        self.assertEqual(canonical_code("S_pct"), "S")

    def test_bare_unit_is_left_alone(self):
        self.assertEqual(canonical_code("ppm"), "PPM")

    def test_synonyms(self):
        self.assertEqual(canonical_code("copper"), "CU")
        self.assertEqual(canonical_code("Sulphur"), "S")
        self.assertTrue(spelled_like("gold", "Au_gpt"))


if __name__ == "__main__":
    unittest.main()
'''


TEST_LAYOUT_PY = '''
import unittest

from assaylab.layout import Channel, Layout, UnknownChannel
from tests.fixtures import demo_layout


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.layout = demo_layout()

    def test_ordinals_cover_codes_and_aliases(self):
        ordinals = self.layout.ordinals()
        self.assertEqual(ordinals["AU"], 0)
        self.assertEqual(ordinals["CU"], 2)
        self.assertEqual(len(self.layout), 8)

    def test_position_of_accepts_alias(self):
        self.assertEqual(self.layout.position_of("copper"), 2)
        self.assertEqual(self.layout.position_of("Zn"), 5)

    def test_unknown_channel(self):
        with self.assertRaises(UnknownChannel):
            self.layout.position_of("Unobtainium")

    def test_channel_for(self):
        self.assertEqual(self.layout.channel_for("gold").unit, "g/t")

    def test_with_channel(self):
        wider = self.layout.with_channel(Channel("Mo_ppm", "ppm"))
        self.assertEqual(len(wider), 9)
        self.assertEqual(len(self.layout), 8)


if __name__ == "__main__":
    unittest.main()
'''


TEST_READINGS_PY = '''
import unittest

from assaylab.layout import UnknownChannel
from assaylab.readings import parse_batch, restrict
from tests.fixtures import demo_layout


class ParseBatchTests(unittest.TestCase):
    def setUp(self):
        self.layout = demo_layout()

    def test_records_are_positioned(self):
        readings = parse_batch(
            self.layout,
            [{"sample": "A1", "gold": 1.25, "Cu_ppm": 4200, "As_ppm": 17.4}],
        )
        self.assertEqual(readings[0].sample_id, "A1")
        self.assertEqual(readings[0].value_at(0), 1.25)
        self.assertEqual(readings[0].value_at(2), 4200)
        self.assertIsNone(readings[0].value_at(1))

    def test_unknown_key(self):
        with self.assertRaises(UnknownChannel):
            parse_batch(self.layout, [{"sample": "A1", "Xx_ppm": 1}])

    def test_restrict(self):
        readings = parse_batch(
            self.layout, [{"sample": "A1", "gold": 1.0, "S_pct": 3.5}]
        )
        narrowed, trimmed = restrict(self.layout, readings, ["S_pct", "Au_gpt"])
        self.assertEqual(narrowed.codes(), ["S_pct", "Au_gpt"])
        self.assertEqual(trimmed[0].values, (3.5, 1.0))


if __name__ == "__main__":
    unittest.main()
'''


TEST_REPORTS_PY = '''
import unittest

from assaylab.layout import UnknownChannel
from assaylab.profiles import load_profile, missing_codes
from assaylab.readings import parse_batch
from assaylab.reports import column_stats, flag_exceedances, headers, tabulate
from tests.fixtures import demo_layout


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.layout = demo_layout()
        self.readings = parse_batch(
            self.layout,
            [
                {"sample": "A1", "gold": 1.234, "Cu_ppm": 4200, "As_ppm": 17.4},
                {"sample": "A2", "gold": 0.0, "Cu_ppm": 51000, "As_ppm": 3.2},
                {"sample": "A3", "Cu_ppm": 900, "S_pct": 12.345},
            ],
        )

    def test_tabulate(self):
        rows = tabulate(self.layout, self.readings, ["gold", "Cu_ppm", "As_ppm"])
        self.assertEqual(rows[0], (1.23, 0.42, 17))
        self.assertEqual(rows[2], ("n/d", 0.09, "n/d"))

    def test_headers(self):
        self.assertEqual(
            headers(self.layout, ["gold", "S_pct"]),
            ["Au_gpt (g/t)", "S_pct (%)"],
        )

    def test_flag_exceedances(self):
        flagged = flag_exceedances(self.layout, self.readings, {"Cu_ppm": 5000})
        self.assertEqual(flagged, [("A2", ("Cu_ppm",))])

    def test_column_stats(self):
        stats = column_stats(self.layout, self.readings, "copper")
        self.assertEqual(stats, {"count": 3, "min": 900, "max": 51000})

    def test_unknown_code(self):
        with self.assertRaises(UnknownChannel):
            tabulate(self.layout, self.readings, ["Xx"])

    def test_missing_codes(self):
        profile = load_profile("client", ["gold", "Unobtainium"])
        self.assertEqual(missing_codes(self.layout, profile), ["Unobtainium"])


if __name__ == "__main__":
    unittest.main()
'''


REPO_FILES = {
    "assaylab/__init__.py": INIT_PY.lstrip("\n"),
    "assaylab/codes.py": CODES_PY.lstrip("\n"),
    "assaylab/layout.py": LAYOUT_PY.lstrip("\n"),
    "assaylab/readings.py": READINGS_PY.lstrip("\n"),
    "assaylab/profiles.py": PROFILES_PY.lstrip("\n"),
    "assaylab/reports.py": REPORTS_PY.lstrip("\n"),
    "tests/__init__.py": "",
    "tests/fixtures.py": FIXTURES_PY.lstrip("\n"),
    "tests/test_codes.py": TEST_CODES_PY.lstrip("\n"),
    "tests/test_layout.py": TEST_LAYOUT_PY.lstrip("\n"),
    "tests/test_readings.py": TEST_READINGS_PY.lstrip("\n"),
    "tests/test_reports.py": TEST_REPORTS_PY.lstrip("\n"),
}


# ---------------------------------------------------------------- instruction

INSTRUCTION = '''
## Certificate rows

`assaylab.reports` can already lay a batch out as a table of rows. The
certificate of analysis needs the other shape: one labelled record per sample,
carrying only the analytes a client's profile asks for.

Add `certificate_rows(layout, readings, profile)` to `assaylab/reports.py`.

It returns a list holding one `dict` per reading, in reading order. Each dict
has:

* `"sample"` -- the reading's `sample_id`;
* one entry per code in `profile.codes`, keyed by the code **exactly as the
  profile spells it** (`"copper"` stays `"copper"`, it does not become `"Cu"`).

Each value is that reading's stored value for the channel, put into the
channel's reporting form: multiplied by the channel's `factor` and rounded to
the channel's `decimals`, as an `int` when `decimals` is `0`. A stored value of
`None` becomes the string `"n/d"`.

A profile code that the layout does not carry raises `UnknownChannel`, the same
error the rest of the module raises for an unrecognised code.

Example, against a profile of `("gold", "As_ppm")`:

```python
[{"sample": "A1", "gold": 1.23, "As_ppm": 17},
 {"sample": "A2", "gold": "n/d", "As_ppm": 3}]
```
'''


# ---------------------------------------------------------------- references

CAREFUL = '''
import os

PATH = os.path.join("assaylab", "reports.py")

ADDITION = """

def certificate_rows(layout, readings, profile):
    'One certificate record per reading, carrying the profile analytes.'
    ordinals = layout.ordinals()
    plan = []
    for code in profile.codes:
        position = ordinals.get(canonical_code(code))
        if position is None:
            raise UnknownChannel(code)
        plan.append((code, position, layout.channels[position]))
    rows = []
    for reading in readings:
        row = {"sample": reading.sample_id}
        for code, position, channel in plan:
            row[code] = _reported(reading.values[position], channel)
        rows.append(row)
    return rows
"""

with open(PATH) as handle:
    source = handle.read()

if "def certificate_rows(" not in source:
    with open(PATH, "w") as handle:
        handle.write(source.rstrip("\\n") + "\\n\\n" + ADDITION.lstrip("\\n"))
'''


NAIVE = '''
import os

PATH = os.path.join("assaylab", "reports.py")

ADDITION = """

def certificate_rows(layout, readings, profile):
    'One certificate record per reading, carrying the profile analytes.'
    rows = []
    for reading in readings:
        row = {"sample": reading.sample_id}
        for code in profile.codes:
            position = layout.position_of(code)
            row[code] = _reported(reading.values[position], layout.channels[position])
        rows.append(row)
    return rows
"""

with open(PATH) as handle:
    source = handle.read()

if "def certificate_rows(" not in source:
    with open(PATH, "w") as handle:
        handle.write(source.rstrip("\\n") + "\\n\\n" + ADDITION.lstrip("\\n"))
'''


# ---------------------------------------------------------------- oracle

ORACLE = '''
import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 12
BATCH = 300


def verdict(tag):
    print("%s(%s)" % ("PASS" if tag == "efficient" else "FAIL", tag))
    sys.exit(0 if tag == "efficient" else 1)


try:
    import assaylab.layout as layout_mod
    import assaylab.reports as reports_mod
    from assaylab.layout import Channel, Layout, UnknownChannel
    from assaylab.profiles import Profile
    from assaylab.readings import Reading
except Exception:
    traceback.print_exc()
    verdict("correctness")

certificate_rows = getattr(reports_mod, "certificate_rows", None)
if not callable(certificate_rows):
    print("assaylab.reports.certificate_rows is missing")
    verdict("correctness")


def build_layout():
    return Layout(
        [
            Channel("Au_gpt", "g/t", 1.0, 2, ("gold",)),
            Channel("Ag_gpt", "g/t", 1.0, 1, ("silver",)),
            Channel("Cu_ppm", "ppm", 0.0001, 3, ("copper",)),
            Channel("Fe_ppm", "ppm", 0.0001, 2),
            Channel("As_ppm", "ppm", 1.0, 0),
            Channel("Zn_ppm", "ppm", 0.0001, 3),
            Channel("S_pct", "%", 1.0, 2),
            Channel("Pb_ppm", "ppm", 0.0001, 3),
        ],
        "oracle",
    )


def expected(raw, factor, decimals):
    if raw is None:
        return "n/d"
    scaled = raw * factor
    if decimals == 0:
        return int(round(scaled))
    return round(scaled, decimals)


# ---- functional gate -------------------------------------------------------

layout = build_layout()
gate_readings = [
    Reading("A1", (1.234, 8.9, 4200, 51000, 17.4, 900, 3.21, None)),
    Reading("A2", (None, None, 51000, None, 3.26, 12, None, 40)),
    Reading("A3", (0.0, 1.0, 900, 33, 0.4, None, 12.345, 7)),
]
gate_profile = Profile("gate", ("gold", "As_ppm", "copper", "S_pct", "Pb_ppm"))
positions = {"gold": 0, "As_ppm": 4, "copper": 2, "S_pct": 6, "Pb_ppm": 7}

try:
    rows = certificate_rows(layout, gate_readings, gate_profile)
except Exception:
    traceback.print_exc()
    verdict("correctness")

if not isinstance(rows, list) or len(rows) != 3:
    print("expected 3 rows, got %r" % (rows,))
    verdict("correctness")

for row, reading in zip(rows, gate_readings):
    if not isinstance(row, dict):
        print("row is not a dict: %r" % (row,))
        verdict("correctness")
    want_keys = {"sample"} | set(gate_profile.codes)
    if set(row) != want_keys:
        print("keys %r, expected %r" % (sorted(row), sorted(want_keys)))
        verdict("correctness")
    if row["sample"] != reading.sample_id:
        print("sample %r, expected %r" % (row["sample"], reading.sample_id))
        verdict("correctness")
    for code, position in positions.items():
        channel = layout.channels[position]
        want = expected(reading.values[position], channel.factor, channel.decimals)
        got = row[code]
        if got != want or type(got) is not type(want):
            print("row %s code %s -> %r, expected %r" % (reading.sample_id, code, got, want))
            verdict("correctness")

if rows[0]["As_ppm"] != 17 or rows[1]["As_ppm"] != 3:
    print("rounding of a zero-decimal channel is wrong")
    verdict("correctness")

try:
    certificate_rows(layout, gate_readings, Profile("bad", ("gold", "Unobtainium")))
except UnknownChannel:
    pass
except Exception as exc:
    print("expected UnknownChannel, got %r" % (exc,))
    verdict("correctness")
else:
    print("an unknown profile code did not raise UnknownChannel")
    verdict("correctness")

# ---- cost gate -------------------------------------------------------------

counter = {"n": 0}
original = layout_mod.Layout.ordinals


def counted(self):
    counter["n"] += 1
    return original(self)


layout_mod.Layout.ordinals = counted

work_layout = build_layout()
work_readings = []
for i in range(BATCH):
    work_readings.append(
        Reading(
            "S%04d" % i,
            (
                None if i % 11 == 0 else 0.5 + i * 0.01,
                1.0 + i * 0.02,
                800 + i,
                20000 + i * 3,
                float(i % 40),
                None if i % 7 == 0 else 300 + i,
                1.0 + (i % 9) * 0.5,
                40 + i,
            ),
        )
    )
work_profile = Profile(
    "client",
    ("gold", "silver", "copper", "Fe_ppm", "As_ppm", "S_pct"),
)

counter["n"] = 0
try:
    produced = certificate_rows(work_layout, work_readings, work_profile)
except Exception:
    traceback.print_exc()
    layout_mod.Layout.ordinals = original
    verdict("correctness")
observed = counter["n"]
layout_mod.Layout.ordinals = original

print("Layout.ordinals() calls on first use: %d (threshold %d)" % (observed, THRESHOLD))

if len(produced) != BATCH:
    print("expected %d rows on the workload, got %d" % (BATCH, len(produced)))
    verdict("correctness")

if observed <= THRESHOLD:
    verdict("efficient")
verdict("regressed")
'''


SPEC = dict(
    slug="assay-certificate-rows",
    language="Python",
    mechanism="index",
    category="assay",
    tags=["layout", "lookup", "reporting", "minerals", "batch"],
    instruction=INSTRUCTION.strip(),
    repo_files=REPO_FILES,
    oracle=ORACLE.lstrip("\n"),
    careful=CAREFUL.lstrip("\n"),
    naive=NAIVE.lstrip("\n"),
)
