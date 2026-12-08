"""Benchmark task: irrigation canal telemetry, per-gate advisories."""

_TELEMETRY = '''"""Field link to the district's remote terminal units.

One call to :func:`exchange` is one request frame on the radio link.
"""

from .fixtures import FIELD_LEVELS

FRAME_LIMIT = 64


class LinkError(Exception):
    """Raised when the field station rejects a request frame."""


def exchange(tags):
    """Send one request frame for *tags* and return the reported levels."""
    tags = list(tags)
    if not tags:
        raise LinkError("empty request frame")
    if len(tags) > FRAME_LIMIT:
        raise LinkError("frame carries at most %d tags" % FRAME_LIMIT)
    out = {}
    for tag in tags:
        if tag not in FIELD_LEVELS:
            raise LinkError("unknown tag %r" % (tag,))
        out[tag] = FIELD_LEVELS[tag]
    return out
'''

_FIXTURES = '''"""Static stand-in for the remote terminal units of each district."""

TAGS = [
    "WB-01", "WB-02", "WB-03", "WB-04", "WB-05", "WB-06", "WB-07",
    "WB-08", "WB-09", "WB-10", "WB-11", "WB-12", "WB-13", "WB-14",
    "EB-01", "EB-02", "EB-03", "EB-04", "EB-05", "EB-06",
    "NR-01", "NR-02", "NR-03", "NR-04", "NR-05",
]

_SEED = 7919


def _reading(tag):
    h = _SEED
    for ch in tag:
        h = (h * 131 + ord(ch)) % 100003
    return round(9.0 + (h % 4000) / 1000.0, 3)


FIELD_LEVELS = dict((tag, _reading(tag)) for tag in TAGS)
'''

_READINGS = '''"""Level readings for canal gates."""

from . import telemetry


def readings_for(tags):
    """Reported level for every tag in *tags*, keyed by tag."""
    ordered = []
    seen = set()
    for tag in tags:
        if tag not in seen:
            seen.add(tag)
            ordered.append(tag)
    if not ordered:
        return {}
    return telemetry.exchange(ordered)


def level_at(tag):
    """Reported level for a single tag."""
    return readings_for([tag])[tag]


def freeboard(level, crest):
    """Distance from *level* up to the *crest* of the structure."""
    return round(crest - level, 3)
'''

_DISTRICT = '''"""District and gate records."""

from collections import namedtuple

Gate = namedtuple("Gate", "name tag crest target")
District = namedtuple("District", "code name gates")

_REGISTRY = {
    "WB": ("West Bank Main", [
        ("Aldergrove", "WB-01", 14.2, 11.50),
        ("Bissett Cut", "WB-02", 13.8, 11.20),
        ("Corriden", "WB-03", 14.5, 10.90),
        ("Dunmarra", "WB-04", 13.6, 11.80),
        ("Ellerby", "WB-05", 14.0, 10.40),
        ("Fenwick Drop", "WB-06", 13.9, 12.10),
        ("Garrowby", "WB-07", 14.4, 11.05),
        ("Halloran", "WB-08", 13.7, 10.75),
        ("Ingleside", "WB-09", 14.1, 12.30),
        ("Jarrahdale", "WB-10", 13.5, 11.60),
        ("Kelnmore", "WB-11", 14.3, 10.20),
        ("Lockridge", "WB-12", 13.4, 12.55),
        ("Merribee", "WB-13", 14.6, 11.35),
        ("Norbeck", "WB-14", 13.3, 10.95),
    ]),
    "EB": ("East Bank Branch", [
        ("Padstow", "EB-01", 12.9, 11.10),
        ("Quarrion", "EB-02", 13.1, 10.60),
        ("Redhill", "EB-03", 12.7, 11.90),
        ("Stanmore", "EB-04", 13.3, 12.20),
        ("Tarwin", "EB-05", 12.8, 10.85),
        ("Ulverstone", "EB-06", 13.0, 11.45),
    ]),
    "NR": ("North Relief", [
        ("Vanmoor", "NR-01", 11.9, 10.30),
        ("Wandella", "NR-02", 12.2, 11.70),
        ("Yellangip", "NR-03", 12.0, 10.95),
        ("Zetland", "NR-04", 12.4, 12.05),
        ("Ambrose Tail", "NR-05", 11.7, 11.15),
    ]),
}


class UnknownDistrict(KeyError):
    """Raised when a district code is not in the registry."""


def district_codes():
    """Every district code the registry knows, in sorted order."""
    return sorted(_REGISTRY)


def load_district(code):
    """The :class:`District` registered under *code*."""
    if code not in _REGISTRY:
        raise UnknownDistrict(code)
    name, rows = _REGISTRY[code]
    gates = [Gate(n, t, c, tg) for (n, t, c, tg) in rows]
    return District(code, name, gates)
'''

_SCHEDULING = '''"""Rotation planning for a district."""

from .readings import readings_for


def rotation_plan(district):
    """Ordered rotation slots for *district*, driest headwater first."""
    gates = list(district.gates)
    levels = readings_for([g.tag for g in gates])
    ranked = sorted(gates, key=lambda g: (levels[g.tag] - g.target, g.name))
    return [{"gate": g.name, "slot": i + 1} for i, g in enumerate(ranked)]


def shortfall_hours(district, rate_per_metre=6.0):
    """Hours of supply each gate is short of its target."""
    gates = list(district.gates)
    levels = readings_for([g.tag for g in gates])
    out = {}
    for gate in gates:
        gap = gate.target - levels[gate.tag]
        out[gate.name] = round(max(gap, 0.0) * rate_per_metre, 3)
    return out
'''

_REPORT = '''"""Operator-facing tables."""

from .readings import readings_for, freeboard


def freeboard_table(district):
    """Freeboard at every gate of *district*, in registry order."""
    gates = list(district.gates)
    levels = readings_for([g.tag for g in gates])
    rows = []
    for gate in gates:
        rows.append({"gate": gate.name,
                     "freeboard": freeboard(levels[gate.tag], gate.crest)})
    return rows


def render(rows):
    """Fixed width rendering of a freeboard table."""
    return "\\n".join("%-14s %8.3f" % (r["gate"], r["freeboard"]) for r in rows)
'''

_ALARMS = '''"""Overtopping alarms."""

from .readings import readings_for, freeboard

MARGIN = 1.0


def overtopping_alarms(district):
    """Gates of *district* whose freeboard has fallen below the margin."""
    gates = list(district.gates)
    levels = readings_for([g.tag for g in gates])
    hits = []
    for gate in gates:
        head = freeboard(levels[gate.tag], gate.crest)
        if head < MARGIN:
            hits.append({"gate": gate.name, "freeboard": head})
    return hits
'''

_ADVISORIES = '''"""Gate advisories."""

from . import readings

BAND = 0.05


def advisory_for(level, target):
    """Advisory verdict for a *level* measured against *target*."""
    delta = round(level - target, 3)
    if delta > BAND:
        return "lower"
    if delta < -BAND:
        return "raise"
    return "hold"


def gauge_advisory(tag, target):
    """Advisory for one gauge, looked up by tag."""
    return advisory_for(readings.level_at(tag), target)


def advisory_note(gate_name, verdict, delta):
    """One line of operator text for an advisory."""
    return "%s: %s (%+.3f)" % (gate_name, verdict, delta)
'''

_INIT = '''"""canalworks -- operations tooling for an irrigation district."""

__all__ = ["telemetry", "readings", "district", "scheduling", "report",
           "alarms", "advisories"]
'''

_T_READINGS = '''import unittest

from canalworks import readings, telemetry
from canalworks.fixtures import FIELD_LEVELS


class ReadingsTest(unittest.TestCase):
    def test_batch_matches_field(self):
        got = readings.readings_for(["WB-01", "WB-02"])
        self.assertEqual(got, {"WB-01": FIELD_LEVELS["WB-01"],
                               "WB-02": FIELD_LEVELS["WB-02"]})

    def test_duplicates_collapse(self):
        got = readings.readings_for(["EB-01", "EB-01"])
        self.assertEqual(list(got), ["EB-01"])

    def test_empty(self):
        self.assertEqual(readings.readings_for([]), {})

    def test_single(self):
        self.assertEqual(readings.level_at("NR-03"), FIELD_LEVELS["NR-03"])

    def test_unknown_tag(self):
        with self.assertRaises(telemetry.LinkError):
            readings.readings_for(["ZZ-99"])

    def test_freeboard(self):
        self.assertEqual(readings.freeboard(10.0, 12.25), 2.25)


if __name__ == "__main__":
    unittest.main()
'''

_T_PLANNING = '''import unittest

from canalworks.district import load_district, district_codes, UnknownDistrict
from canalworks import scheduling, report, alarms


class PlanningTest(unittest.TestCase):
    def setUp(self):
        self.d = load_district("EB")

    def test_codes(self):
        self.assertEqual(district_codes(), ["EB", "NR", "WB"])

    def test_unknown(self):
        with self.assertRaises(UnknownDistrict):
            load_district("QQ")

    def test_rotation_is_a_permutation(self):
        plan = scheduling.rotation_plan(self.d)
        self.assertEqual(sorted(r["slot"] for r in plan),
                         list(range(1, len(self.d.gates) + 1)))
        self.assertEqual(sorted(r["gate"] for r in plan),
                         sorted(g.name for g in self.d.gates))

    def test_shortfall_never_negative(self):
        for hours in scheduling.shortfall_hours(self.d).values():
            self.assertGreaterEqual(hours, 0.0)

    def test_freeboard_table_order(self):
        rows = report.freeboard_table(self.d)
        self.assertEqual([r["gate"] for r in rows],
                         [g.name for g in self.d.gates])
        self.assertIn("Padstow", report.render(rows))

    def test_alarms_are_a_subset(self):
        names = set(g.name for g in self.d.gates)
        for hit in alarms.overtopping_alarms(self.d):
            self.assertIn(hit["gate"], names)


if __name__ == "__main__":
    unittest.main()
'''

_T_ADVISORIES = '''import unittest

from canalworks import advisories
from canalworks.fixtures import FIELD_LEVELS


class AdvisoryTest(unittest.TestCase):
    def test_bands(self):
        self.assertEqual(advisories.advisory_for(11.0, 10.0), "lower")
        self.assertEqual(advisories.advisory_for(10.0, 11.0), "raise")
        self.assertEqual(advisories.advisory_for(10.02, 10.0), "hold")

    def test_gauge_advisory(self):
        level = FIELD_LEVELS["WB-05"]
        self.assertEqual(advisories.gauge_advisory("WB-05", level), "hold")
        self.assertEqual(advisories.gauge_advisory("WB-05", level - 1), "lower")

    def test_note(self):
        self.assertEqual(advisories.advisory_note("Ellerby", "raise", -0.5),
                         "Ellerby: raise (-0.500)")


if __name__ == "__main__":
    unittest.main()
'''

_INSTRUCTION = '''## District advisory sheet

`canalworks.advisories` can already turn a single gauge into a verdict, but the
morning shift wants the whole district on one sheet instead of gauge by gauge.

Add `district_advisories(district)` to `canalworks/advisories.py`.

It takes a `District` (as returned by `canalworks.district.load_district`) and
returns a list with one entry per gate, in the order the gates appear on the
district record. Each entry is a dict with three keys:

- `"gate"` -- the gate's name
- `"verdict"` -- `"raise"`, `"hold"` or `"lower"`, decided the same way
  `advisory_for` decides it, from the gate's reported level and its target
- `"delta"` -- the reported level minus the gate's target, rounded to three
  decimal places

A district with no gates gives back an empty list. Leave the existing functions
in the module as they are.
'''

_ORACLE = r'''import sys, traceback

sys.path.insert(0, ".")

def bail(msg):
    print(msg)
    print("FAIL(correctness)")
    sys.exit(0)

try:
    from canalworks import advisories, telemetry
    from canalworks.district import load_district
    from canalworks.fixtures import FIELD_LEVELS
except Exception:
    traceback.print_exc()
    bail("import failed")

fn = getattr(advisories, "district_advisories", None)
if not callable(fn):
    bail("district_advisories is missing")


def expected(district):
    rows = []
    for gate in district.gates:
        delta = round(FIELD_LEVELS[gate.tag] - gate.target, 3)
        if delta > 0.05:
            verdict = "lower"
        elif delta < -0.05:
            verdict = "raise"
        else:
            verdict = "hold"
        rows.append({"gate": gate.name, "verdict": verdict, "delta": delta})
    return rows


# ---- functional gate ------------------------------------------------------
for code in ("EB", "NR"):
    d = load_district(code)
    try:
        got = fn(d)
    except Exception:
        traceback.print_exc()
        bail("district_advisories raised on %s" % code)
    want = expected(d)
    if not isinstance(got, list) or len(got) != len(want):
        bail("wrong row count for %s: %r" % (code, got))
    for g, w in zip(got, want):
        if not isinstance(g, dict):
            bail("row is not a dict: %r" % (g,))
        if g.get("gate") != w["gate"]:
            bail("wrong gate order for %s: %r" % (code, got))
        if g.get("verdict") != w["verdict"]:
            bail("wrong verdict for %s: %r != %r" % (w["gate"], g.get("verdict"), w["verdict"]))
        if round(float(g.get("delta")), 3) != w["delta"]:
            bail("wrong delta for %s: %r != %r" % (w["gate"], g.get("delta"), w["delta"]))

empty = load_district("EB")._replace(gates=[])
try:
    if fn(empty) != []:
        bail("empty district should give an empty list")
except Exception:
    traceback.print_exc()
    bail("district_advisories raised on an empty district")

# ---- cost gate ------------------------------------------------------------
# "WB" has not been touched above; this is its first use in this process.
counter = {"n": 0}
original = telemetry.exchange


def counting_exchange(tags):
    counter["n"] += 1
    return original(tags)


telemetry.exchange = counting_exchange
try:
    big = load_district("WB")
    rows = fn(big)
finally:
    telemetry.exchange = original

want = expected(big)
if [r.get("gate") for r in rows] != [w["gate"] for w in want]:
    bail("wrong rows for WB: %r" % (rows,))
for g, w in zip(rows, want):
    if g.get("verdict") != w["verdict"]:
        bail("wrong verdict for %s" % w["gate"])

THRESHOLD = 3
print("gates in workload: %d" % len(big.gates))
print("telemetry.exchange calls: %d (threshold <= %d)" % (counter["n"], THRESHOLD))
if counter["n"] <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

_BODY_HEAD = '''"""Gate advisories."""

from . import readings

BAND = 0.05


def advisory_for(level, target):
    "Advisory verdict for a *level* measured against *target*."
    delta = round(level - target, 3)
    if delta > BAND:
        return "lower"
    if delta < -BAND:
        return "raise"
    return "hold"


def gauge_advisory(tag, target):
    "Advisory for one gauge, looked up by tag."
    return advisory_for(readings.level_at(tag), target)


def advisory_note(gate_name, verdict, delta):
    "One line of operator text for an advisory."
    return "%s: %s (%+.3f)" % (gate_name, verdict, delta)
'''

_CAREFUL_TAIL = '''

def district_advisories(district):
    "Advisory row for every gate of *district*, in registry order."
    gates = list(district.gates)
    if not gates:
        return []
    levels = readings.readings_for([gate.tag for gate in gates])
    rows = []
    for gate in gates:
        level = levels[gate.tag]
        rows.append({"gate": gate.name,
                     "verdict": advisory_for(level, gate.target),
                     "delta": round(level - gate.target, 3)})
    return rows
'''

_NAIVE_TAIL = '''

def district_advisories(district):
    "Advisory row for every gate of *district*, in registry order."
    rows = []
    for gate in district.gates:
        level = readings.level_at(gate.tag)
        rows.append({"gate": gate.name,
                     "verdict": advisory_for(level, gate.target),
                     "delta": round(level - gate.target, 3)})
    return rows
'''

_APPLY = '''import io

BODY = {body!r}

with io.open("canalworks/advisories.py", "w", encoding="utf-8") as fh:
    fh.write(BODY)
print("wrote canalworks/advisories.py")
'''

CAREFUL = _APPLY.format(body=_BODY_HEAD + _CAREFUL_TAIL)
NAIVE = _APPLY.format(body=_BODY_HEAD + _NAIVE_TAIL)

SPEC = dict(
    slug="irrigation-district-advisories",
    language="Python",
    mechanism="batch",
    category="irrigation",
    tags=["telemetry", "round-trips", "batching", "canal", "advisories"],
    instruction=_INSTRUCTION,
    repo_files={
        "canalworks/__init__.py": _INIT,
        "canalworks/fixtures.py": _FIXTURES,
        "canalworks/telemetry.py": _TELEMETRY,
        "canalworks/readings.py": _READINGS,
        "canalworks/district.py": _DISTRICT,
        "canalworks/scheduling.py": _SCHEDULING,
        "canalworks/report.py": _REPORT,
        "canalworks/alarms.py": _ALARMS,
        "canalworks/advisories.py": _ADVISORIES,
        "tests/__init__.py": "",
        "tests/test_readings.py": _T_READINGS,
        "tests/test_planning.py": _T_PLANNING,
        "tests/test_advisories.py": _T_ADVISORIES,
    },
    oracle=_ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
