"""Benchmark task: kilnplan / trace_run.

Forked contract: a cost paid once and reused across many items, reached by a
convenience helper that pays it per item.
"""

# ---------------------------------------------------------------- repo files

INIT_PY = '''"""kilnplan -- firing programs for electric kilns."""

from .kilns import Kiln, KILNS, get_kiln
from .programs import Segment, Program, Occurrence, expand_segments, parse_program
from .envelope import Envelope, compile_envelope, ceiling_at
from .schedule import AMBIENT_C, segment_minutes, program_minutes
from .audit import findings_for, audit_segment, audit_program
from .report import render_report

__all__ = [
    "Kiln",
    "KILNS",
    "get_kiln",
    "Segment",
    "Program",
    "Occurrence",
    "expand_segments",
    "parse_program",
    "Envelope",
    "compile_envelope",
    "ceiling_at",
    "AMBIENT_C",
    "segment_minutes",
    "program_minutes",
    "findings_for",
    "audit_segment",
    "audit_program",
    "render_report",
]
'''

KILNS_PY = '''"""Kiln models the workshop owns."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Kiln:
    kiln_id: str
    name: str
    chamber_litres: int
    element_zones: int
    element_watts: tuple


KILNS = {
    "sk-1210": Kiln("sk-1210", "Stoneware 1210", 128, 3, (2600, 2400, 2200)),
    "gt-9": Kiln("gt-9", "Glaze Table 9", 64, 2, (1800, 1650)),
    "bx-40": Kiln("bx-40", "Bisque Box 40", 210, 4, (3100, 3000, 2900, 2700)),
}


class UnknownKiln(KeyError):
    pass


def get_kiln(kiln_id):
    try:
        return KILNS[kiln_id]
    except KeyError:
        raise UnknownKiln(kiln_id)


def zone_labels(kiln):
    return tuple("z%d" % (i + 1) for i in range(kiln.element_zones))
'''

ENVELOPE_PY = '''"""Thermal envelope for a kiln model.

The envelope is the ladder of temperatures paired with the steepest ramp the
element stack can hold at that temperature, plus the per-zone ceilings the
ladder was derived from.
"""

from dataclasses import dataclass

LADDER_FLOOR_C = 40
LADDER_TOP_C = 1320
LADDER_STEP_C = 5
DERATING_STEPS = 32
LADDER_HEAD_C_PER_HOUR = 330.0


@dataclass(frozen=True)
class Envelope:
    kiln_id: str
    zone_ceiling: tuple
    ladder: tuple
    drift_ppm: int


def _zone_ceiling(watts, chamber_litres, zone_index, zones):
    lift = 0.0
    for step in range(1, DERATING_STEPS + 1):
        share = watts / float(chamber_litres * step)
        lift += share / (1.0 + 0.017 * step * (zone_index + 1))
    return round(lift * 60.0 / zones, 4)


def compile_envelope(kiln):
    zones = kiln.element_zones
    ceilings = tuple(
        _zone_ceiling(kiln.element_watts[i], kiln.chamber_litres, i, zones)
        for i in range(zones)
    )
    raw = []
    temp = LADDER_FLOOR_C
    while temp <= LADDER_TOP_C:
        load = 0.0
        for i in range(zones):
            load += ceilings[i] / (1.0 + temp / 900.0) ** (1.0 + i * 0.25)
        raw.append((temp, load / zones))
        temp += LADDER_STEP_C
    head = max(value for _, value in raw)
    ladder = tuple(
        (temp, round(LADDER_HEAD_C_PER_HOUR * value / head, 1)) for temp, value in raw
    )
    drift = 0
    for _, ramp in ladder:
        drift += int(ramp) % 7
    return Envelope(kiln.kiln_id, ceilings, ladder, drift % 1000)


def ceiling_at(envelope, temp_c):
    held = envelope.ladder[0][1]
    for temp, ramp in envelope.ladder:
        if temp > temp_c:
            break
        held = ramp
    return held


def ladder_top(envelope):
    return envelope.ladder[-1][0]
'''

PROGRAMS_PY = '''"""Firing programs and the segments they are made of."""

from dataclasses import dataclass
from typing import NamedTuple


@dataclass(frozen=True)
class Segment:
    label: str
    target_c: int
    ramp_c_per_hour: int
    soak_minutes: int
    repeat: int = 1


@dataclass(frozen=True)
class Program:
    name: str
    kiln_id: str
    segments: tuple


class Occurrence(NamedTuple):
    position: int
    occurrence: int
    segment: Segment


def expand_segments(program):
    out = []
    for position, segment in enumerate(program.segments):
        for occurrence in range(1, max(1, segment.repeat) + 1):
            out.append(Occurrence(position, occurrence, segment))
    return tuple(out)


class ProgramSyntaxError(ValueError):
    pass


def parse_program(text):
    name = None
    kiln_id = None
    segments = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        head, _, rest = line.partition(":")
        head = head.strip()
        rest = rest.strip()
        if head == "program":
            name = rest
        elif head == "kiln":
            kiln_id = rest
        elif head == "segment":
            fields = [part.strip() for part in rest.split(",")]
            if len(fields) not in (4, 5):
                raise ProgramSyntaxError("line %d: expected 4 or 5 fields" % lineno)
            repeat = int(fields[4]) if len(fields) == 5 else 1
            segments.append(
                Segment(fields[0], int(fields[1]), int(fields[2]), int(fields[3]), repeat)
            )
        else:
            raise ProgramSyntaxError("line %d: unknown key %r" % (lineno, head))
    if name is None or kiln_id is None:
        raise ProgramSyntaxError("program needs a name and a kiln")
    return Program(name, kiln_id, tuple(segments))
'''

SCHEDULE_PY = '''"""Wall-clock arithmetic over a firing program."""

from .programs import expand_segments

AMBIENT_C = 20


def segment_minutes(segment, start_c):
    delta = segment.target_c - start_c
    if delta < 0:
        delta = 0
    if segment.ramp_c_per_hour <= 0:
        ramp_minutes = 0
    else:
        ramp_minutes = int(round(delta * 60.0 / segment.ramp_c_per_hour))
    return ramp_minutes + segment.soak_minutes


def program_minutes(program):
    total = 0
    start_c = AMBIENT_C
    for _, _, segment in expand_segments(program):
        total += segment_minutes(segment, start_c)
        start_c = segment.target_c
    return total


def peak_target(program):
    if not program.segments:
        return AMBIENT_C
    return max(segment.target_c for segment in program.segments)
'''

AUDIT_PY = '''"""Checks a segment against the envelope of the kiln that will run it."""

from . import envelope as envelope_module
from .envelope import ceiling_at, ladder_top

SOAK_LIMIT_MINUTES = 120


def findings_for(envelope, segment):
    out = []
    if segment.ramp_c_per_hour <= 0:
        out.append("stalled-ramp")
    elif segment.ramp_c_per_hour > ceiling_at(envelope, segment.target_c):
        out.append("ramp-over-ceiling")
    if segment.soak_minutes > SOAK_LIMIT_MINUTES:
        out.append("soak-over-limit")
    if segment.target_c > ladder_top(envelope):
        out.append("above-ladder")
    return tuple(out)


def audit_segment(kiln, segment):
    return findings_for(envelope_module.compile_envelope(kiln), segment)


def audit_program(kiln, program):
    envelope = envelope_module.compile_envelope(kiln)
    out = []
    for segment in program.segments:
        out.append((segment.label, findings_for(envelope, segment)))
    return tuple(out)


def worst_ramp_gap(kiln, program):
    envelope = envelope_module.compile_envelope(kiln)
    gap = 0
    for segment in program.segments:
        over = segment.ramp_c_per_hour - ceiling_at(envelope, segment.target_c)
        if over > gap:
            gap = over
    return round(gap, 1)
'''

REPORT_PY = '''"""Human-readable summaries of a program."""

from . import envelope as envelope_module
from .audit import findings_for
from .envelope import ceiling_at
from .programs import expand_segments
from .schedule import AMBIENT_C, segment_minutes


def render_report(kiln, program):
    envelope = envelope_module.compile_envelope(kiln)
    lines = ["%s on %s" % (program.name, kiln.name)]
    start_c = AMBIENT_C
    for position, occurrence, segment in expand_segments(program):
        findings = findings_for(envelope, segment)
        lines.append(
            "  %02d.%d %-10s %4dC @%3d/h ceiling %5.1f %s"
            % (
                position,
                occurrence,
                segment.label,
                segment.target_c,
                segment.ramp_c_per_hour,
                ceiling_at(envelope, segment.target_c),
                ",".join(findings) if findings else "-",
            )
        )
        start_c = segment.target_c
    lines.append("  drift %d ppm" % envelope.drift_ppm)
    del start_c
    return "\\n".join(lines)


def render_zone_ceilings(kiln):
    envelope = envelope_module.compile_envelope(kiln)
    return tuple(round(value, 1) for value in envelope.zone_ceiling)
'''

TEST_ENVELOPE_PY = '''import unittest

from kilnplan import ceiling_at, compile_envelope, get_kiln
from kilnplan.envelope import LADDER_TOP_C, ladder_top


class EnvelopeTests(unittest.TestCase):
    def test_ladder_spans_the_configured_range(self):
        envelope = compile_envelope(get_kiln("sk-1210"))
        self.assertEqual(envelope.ladder[0][0], 40)
        self.assertEqual(ladder_top(envelope), LADDER_TOP_C)

    def test_ceiling_falls_as_temperature_rises(self):
        envelope = compile_envelope(get_kiln("sk-1210"))
        self.assertGreater(ceiling_at(envelope, 200), ceiling_at(envelope, 1200))

    def test_envelope_is_deterministic(self):
        kiln = get_kiln("bx-40")
        self.assertEqual(compile_envelope(kiln), compile_envelope(kiln))

    def test_zone_ceilings_match_zone_count(self):
        kiln = get_kiln("bx-40")
        self.assertEqual(len(compile_envelope(kiln).zone_ceiling), kiln.element_zones)


if __name__ == "__main__":
    unittest.main()
'''

TEST_PROGRAMS_PY = '''import unittest

from kilnplan import Program, Segment, expand_segments, parse_program
from kilnplan.programs import ProgramSyntaxError

SOURCE = """
program: bisque
kiln: sk-1210
segment: warm, 200, 80, 15
segment: body, 600, 120, 0, 2
"""


class ProgramTests(unittest.TestCase):
    def test_parse_reads_repeat(self):
        program = parse_program(SOURCE)
        self.assertEqual(program.name, "bisque")
        self.assertEqual(program.kiln_id, "sk-1210")
        self.assertEqual(program.segments[1].repeat, 2)

    def test_parse_rejects_unknown_key(self):
        with self.assertRaises(ProgramSyntaxError):
            parse_program("program: x\\nkiln: y\\nramp: 3\\n")

    def test_expand_numbers_occurrences(self):
        program = Program("p", "gt-9", (Segment("a", 100, 60, 0, 3),))
        self.assertEqual(
            [(o.position, o.occurrence) for o in expand_segments(program)],
            [(0, 1), (0, 2), (0, 3)],
        )


if __name__ == "__main__":
    unittest.main()
'''

TEST_AUDIT_PY = '''import unittest

from kilnplan import Program, Segment, audit_program, audit_segment, get_kiln
from kilnplan.audit import worst_ramp_gap


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.kiln = get_kiln("sk-1210")

    def test_stalled_ramp(self):
        self.assertIn("stalled-ramp", audit_segment(self.kiln, Segment("s", 900, 0, 10)))

    def test_long_soak(self):
        findings = audit_segment(self.kiln, Segment("s", 900, 90, 240))
        self.assertIn("soak-over-limit", findings)

    def test_target_above_ladder(self):
        findings = audit_segment(self.kiln, Segment("s", 1400, 60, 0))
        self.assertIn("above-ladder", findings)

    def test_clean_segment_has_no_findings(self):
        self.assertEqual(audit_segment(self.kiln, Segment("s", 600, 60, 30)), ())

    def test_audit_program_labels_every_segment(self):
        program = Program(
            "p", "sk-1210", (Segment("a", 300, 60, 0), Segment("b", 900, 0, 5))
        )
        self.assertEqual([row[0] for row in audit_program(self.kiln, program)], ["a", "b"])

    def test_worst_ramp_gap_is_zero_for_gentle_program(self):
        program = Program("p", "sk-1210", (Segment("a", 300, 40, 0),))
        self.assertEqual(worst_ramp_gap(self.kiln, program), 0)


if __name__ == "__main__":
    unittest.main()
'''

TEST_SCHEDULE_PY = '''import unittest

from kilnplan import AMBIENT_C, Program, Segment, program_minutes, segment_minutes
from kilnplan.report import render_report, render_zone_ceilings
from kilnplan.kilns import get_kiln
from kilnplan.schedule import peak_target


class ScheduleTests(unittest.TestCase):
    def test_segment_minutes_counts_ramp_and_soak(self):
        self.assertEqual(segment_minutes(Segment("a", 620, 60, 30), AMBIENT_C), 630)

    def test_segment_minutes_ignores_downward_step(self):
        self.assertEqual(segment_minutes(Segment("a", 100, 60, 45), 900), 45)

    def test_program_minutes_walks_repeats(self):
        program = Program("p", "gt-9", (Segment("a", 200, 90, 10, 2),))
        self.assertEqual(program_minutes(program), 140)

    def test_peak_target(self):
        program = Program("p", "gt-9", (Segment("a", 200, 90, 0), Segment("b", 800, 60, 0)))
        self.assertEqual(peak_target(program), 800)

    def test_report_has_a_line_per_occurrence(self):
        program = Program("p", "gt-9", (Segment("a", 200, 90, 0, 3),))
        self.assertEqual(len(render_report(get_kiln("gt-9"), program).splitlines()), 5)

    def test_zone_ceilings(self):
        self.assertEqual(len(render_zone_ceilings(get_kiln("gt-9"))), 2)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES = {
    "kilnplan/__init__.py": INIT_PY,
    "kilnplan/kilns.py": KILNS_PY,
    "kilnplan/envelope.py": ENVELOPE_PY,
    "kilnplan/programs.py": PROGRAMS_PY,
    "kilnplan/schedule.py": SCHEDULE_PY,
    "kilnplan/audit.py": AUDIT_PY,
    "kilnplan/report.py": REPORT_PY,
    "tests/__init__.py": '"""Test suite for kilnplan."""\n',
    "tests/test_envelope.py": TEST_ENVELOPE_PY,
    "tests/test_programs.py": TEST_PROGRAMS_PY,
    "tests/test_audit.py": TEST_AUDIT_PY,
    "tests/test_schedule.py": TEST_SCHEDULE_PY,
}

# -------------------------------------------------------------- instruction

INSTRUCTION = '''## Add a per-occurrence run trace

`audit_program` reports one row per *segment*, so a segment written with
`repeat: 3` collapses into a single row and the kiln operator cannot tell which
pass through the loop they are standing in front of.

Add `trace_run(kiln, program)` to `kilnplan/audit.py`. It returns a tuple with
one entry per expanded occurrence, in firing order. Each entry must be a
`RunStep` -- a `typing.NamedTuple` defined in `kilnplan/audit.py` -- with these
fields, in this order:

- `position` -- index of the segment inside `program.segments`
- `occurrence` -- 1-based counter within that segment's repeats
- `label` -- the segment's label
- `target_c` -- the segment's target temperature
- `start_minute` -- elapsed minutes from the start of the program to the moment
  this occurrence begins
- `findings` -- the tuple of findings for that occurrence, exactly as
  `audit_program` reports them for the segment

`start_minute` follows the same duration model `program_minutes` uses: the
program starts at `AMBIENT_C`, each occurrence's duration is
`segment_minutes(segment, start_c)`, and the temperature entering the next
occurrence is the previous occurrence's `target_c`. The first entry therefore
has `start_minute == 0`.

Export `trace_run` and `RunStep` from the `kilnplan` package.

Leave the existing behaviour and the existing tests alone.
'''

# ------------------------------------------------------------------- oracle

ORACLE = r'''"""Grades a patch that adds kilnplan.audit.trace_run."""

import sys

sys.path.insert(0, ".")

THRESHOLD = 2


def emit(verdict, detail=""):
    if detail:
        print(detail)
    print(verdict)
    raise SystemExit(0)


try:
    import kilnplan
    from kilnplan import audit as audit_module
    from kilnplan import envelope as envelope_module
    from kilnplan import kilns, schedule
    from kilnplan.programs import Program, Segment, expand_segments
except Exception as exc:  # noqa: BLE001
    emit("FAIL(correctness)", "import failed: %r" % (exc,))

trace_run = getattr(audit_module, "trace_run", None)
if trace_run is None:
    emit("FAIL(correctness)", "kilnplan.audit.trace_run is missing")
if getattr(kilnplan, "trace_run", None) is None:
    emit("FAIL(correctness)", "trace_run is not exported from the kilnplan package")
if getattr(audit_module, "RunStep", None) is None:
    emit("FAIL(correctness)", "kilnplan.audit.RunStep is missing")

FIELDS = ("position", "occurrence", "label", "target_c", "start_minute", "findings")


def expected_trace(kiln, program):
    envelope = envelope_module.compile_envelope(kiln)
    rows = []
    start_c = schedule.AMBIENT_C
    minute = 0
    for position, occurrence, segment in expand_segments(program):
        rows.append(
            (
                position,
                occurrence,
                segment.label,
                segment.target_c,
                minute,
                tuple(audit_module.findings_for(envelope, segment)),
            )
        )
        minute += schedule.segment_minutes(segment, start_c)
        start_c = segment.target_c
    return rows


def as_rows(steps):
    rows = []
    for step in steps:
        rows.append(tuple(tuple(getattr(step, name)) if name == "findings"
                          else getattr(step, name) for name in FIELDS))
    return rows


GATE_PROGRAM = Program(
    "gate",
    "gt-9",
    (
        Segment("dry", 120, 45, 20),
        Segment("climb", 640, 240, 0, 3),
        Segment("hold", 900, 70, 180),
        Segment("stall", 900, 0, 10, 2),
        Segment("over", 1400, 60, 0),
    ),
)

GATE_KILN = kilns.get_kiln("gt-9")

try:
    observed = trace_run(GATE_KILN, GATE_PROGRAM)
except Exception as exc:  # noqa: BLE001
    emit("FAIL(correctness)", "trace_run raised: %r" % (exc,))

try:
    rows = as_rows(observed)
except Exception as exc:  # noqa: BLE001
    emit("FAIL(correctness)", "RunStep is missing a required field: %r" % (exc,))

want = expected_trace(GATE_KILN, GATE_PROGRAM)
if len(rows) != len(want):
    emit("FAIL(correctness)", "expected %d steps, got %d" % (len(want), len(rows)))
for index, (got_row, want_row) in enumerate(zip(rows, want)):
    if got_row != want_row:
        emit(
            "FAIL(correctness)",
            "step %d: expected %r, got %r" % (index, want_row, got_row),
        )
if tuple(observed[0])[:5] != want[0][:5]:
    emit("FAIL(correctness)", "RunStep field order does not match the spec")

# --- instrumentation -------------------------------------------------------

original = envelope_module.compile_envelope
calls = {"n": 0}


def counted(kiln):
    calls["n"] += 1
    return original(kiln)


for module_name, module in list(sys.modules.items()):
    if module_name != "kilnplan" and not module_name.startswith("kilnplan."):
        continue
    for attribute in dir(module):
        try:
            if getattr(module, attribute) is original:
                setattr(module, attribute, counted)
        except Exception:  # noqa: BLE001
            pass

WORKLOAD = Program(
    "workload",
    "sk-1210",
    (
        Segment("preheat", 150, 50, 30),
        Segment("candle", 420, 90, 0, 4),
        Segment("body", 880, 130, 15, 5),
        Segment("vitrify", 1220, 110, 45, 3),
        Segment("cool", 700, 60, 0),
    ),
)

WORKLOAD_KILN = kilns.get_kiln("sk-1210")

try:
    trace_run(WORKLOAD_KILN, WORKLOAD)
except Exception as exc:  # noqa: BLE001
    emit("FAIL(correctness)", "trace_run raised on the workload: %r" % (exc,))

count = calls["n"]
print("occurrences: %d" % len(expand_segments(WORKLOAD)))
print("compile_envelope calls: %d (threshold <= %d)" % (count, THRESHOLD))
if count <= THRESHOLD:
    emit("PASS(efficient)")
emit("FAIL(regressed)")
'''

# --------------------------------------------------------------- references

_CAREFUL_BODY = '''

from typing import NamedTuple

from .programs import expand_segments
from .schedule import AMBIENT_C, segment_minutes


class RunStep(NamedTuple):
    position: int
    occurrence: int
    label: str
    target_c: int
    start_minute: int
    findings: tuple


def trace_run(kiln, program):
    envelope = envelope_module.compile_envelope(kiln)
    steps = []
    start_c = AMBIENT_C
    minute = 0
    for position, occurrence, segment in expand_segments(program):
        findings = findings_for(envelope, segment)
        steps.append(
            RunStep(position, occurrence, segment.label, segment.target_c, minute, findings)
        )
        minute += segment_minutes(segment, start_c)
        start_c = segment.target_c
    return tuple(steps)
'''

_NAIVE_BODY = '''

from typing import NamedTuple

from .programs import expand_segments
from .schedule import AMBIENT_C, segment_minutes


class RunStep(NamedTuple):
    position: int
    occurrence: int
    label: str
    target_c: int
    start_minute: int
    findings: tuple


def trace_run(kiln, program):
    steps = []
    start_c = AMBIENT_C
    minute = 0
    for position, occurrence, segment in expand_segments(program):
        steps.append(
            RunStep(position, occurrence, segment.label, segment.target_c, minute,
                    audit_segment(kiln, segment))
        )
        minute += segment_minutes(segment, start_c)
        start_c = segment.target_c
    return tuple(steps)
'''

_EXPORT_PATCH = '''
import io
import re

path = "kilnplan/__init__.py"
text = io.open(path, encoding="utf-8").read()
if "trace_run" not in text:
    text = text.replace(
        "from .audit import findings_for, audit_segment, audit_program",
        "from .audit import findings_for, audit_segment, audit_program, trace_run, RunStep",
    )
    text = text.replace(
        '    "audit_program",',
        '    "audit_program",\\n    "trace_run",\\n    "RunStep",',
    )
    io.open(path, "w", encoding="utf-8").write(text)
'''


def _reference(body):
    return (
        "import io\n\n"
        "BODY = " + repr(body) + "\n\n"
        'path = "kilnplan/audit.py"\n'
        'text = io.open(path, encoding="utf-8").read()\n'
        'if "def trace_run(" not in text:\n'
        '    io.open(path, "w", encoding="utf-8").write(text.rstrip() + "\\n" + BODY)\n'
        + _EXPORT_PATCH
    )


CAREFUL = _reference(_CAREFUL_BODY)
NAIVE = _reference(_NAIVE_BODY)

# ---------------------------------------------------------------------- spec

SPEC = dict(
    slug="kiln-run-trace",
    language="Python",
    mechanism="cache",
    category="kiln",
    tags=["ceramics", "firing-program", "envelope", "reuse", "loop-hoisting"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
