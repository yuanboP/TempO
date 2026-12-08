import io

BODY = '\n\nfrom typing import NamedTuple\n\nfrom .programs import expand_segments\nfrom .schedule import AMBIENT_C, segment_minutes\n\n\nclass RunStep(NamedTuple):\n    position: int\n    occurrence: int\n    label: str\n    target_c: int\n    start_minute: int\n    findings: tuple\n\n\ndef trace_run(kiln, program):\n    envelope = envelope_module.compile_envelope(kiln)\n    steps = []\n    start_c = AMBIENT_C\n    minute = 0\n    for position, occurrence, segment in expand_segments(program):\n        findings = findings_for(envelope, segment)\n        steps.append(\n            RunStep(position, occurrence, segment.label, segment.target_c, minute, findings)\n        )\n        minute += segment_minutes(segment, start_c)\n        start_c = segment.target_c\n    return tuple(steps)\n'

path = "kilnplan/audit.py"
text = io.open(path, encoding="utf-8").read()
if "def trace_run(" not in text:
    io.open(path, "w", encoding="utf-8").write(text.rstrip() + "\n" + BODY)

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
        '    "audit_program",\n    "trace_run",\n    "RunStep",',
    )
    io.open(path, "w", encoding="utf-8").write(text)
