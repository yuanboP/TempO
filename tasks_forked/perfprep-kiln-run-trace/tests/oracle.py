"""Grades a patch that adds kilnplan.audit.trace_run."""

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
