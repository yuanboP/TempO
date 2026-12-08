"""Grades assaylab.batch.run_inline: correctness first, then compile pressure."""

import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 6
PANEL_COUNT = 60

GATE_SOURCE = """
require ph
require turbidity
scale turbidity 0.5
offset ph -0.1
flag ph > 8.2 as alkaline
flag turbidity > 3.0 as cloudy
grade cloudy alkaline -> reject
grade cloudy -> rework
default pass
"""

WORK_SOURCE = """
# distinct text, first compiled by the measured call
require lead
require moisture
require sheen
scale lead 1.25
offset moisture 0.5
flag lead >= 40 as heavy
flag moisture > 25 as damp
flag sheen > 0.75 as filmed
grade heavy damp -> reject
grade heavy -> quarantine
grade filmed -> rework
default release
"""


def fail(kind, detail):
    print("assaylab.batch.run_inline: %s" % detail)
    print(kind)
    raise SystemExit(0 if kind.startswith("PASS") else 1)


try:
    import assaylab
    from assaylab import batch, compiler
    from assaylab.samples import MissingChannel, Sample
except Exception as exc:  # pragma: no cover - import failure
    fail("FAIL(correctness)", "package does not import: %r" % exc)

run_inline = getattr(batch, "run_inline", None)
if not callable(run_inline):
    fail("FAIL(correctness)", "batch.run_inline is missing")


def panels(count, seed_source):
    made = []
    for i in range(count):
        made.append(
            Sample(
                sample_id="P-%03d" % i,
                channels={
                    "ph": 6.5 + (i % 11) * 0.3,
                    "turbidity": (i % 9) * 1.1,
                    "lead": 5.0 + (i % 13) * 4.0,
                    "moisture": 15.0 + (i % 7) * 3.0,
                    "sheen": (i % 5) * 0.3,
                },
                batch="B%d" % (i % 3),
            )
        )
    return made


def expected(source, samples):
    protocol = compiler.compile_protocol(source)
    return [protocol.run(sample) for sample in samples]


# ---------------------------------------------------------------- correctness
gate_samples = panels(17, GATE_SOURCE)

try:
    got = run_inline(GATE_SOURCE, gate_samples)
except Exception as exc:
    fail("FAIL(correctness)", "raised on a valid run: %r" % exc)

want = expected(GATE_SOURCE, gate_samples)

if not isinstance(got, list):
    fail("FAIL(correctness)", "expected a list, got %r" % type(got).__name__)
if len(got) != len(want):
    fail("FAIL(correctness)", "expected %d verdicts, got %d" % (len(want), len(got)))
for a, b in zip(got, want):
    if a.sample_id != b.sample_id:
        fail("FAIL(correctness)", "verdicts are out of order: %r" % a.sample_id)
    if tuple(a.flags) != tuple(b.flags) or a.grade != b.grade:
        fail("FAIL(correctness)", "wrong verdict for %s: %r/%r" % (a.sample_id, a.flags, a.grade))
    if dict(a.readings) != dict(b.readings):
        fail("FAIL(correctness)", "wrong readings for %s" % a.sample_id)

if run_inline(GATE_SOURCE, []) != []:
    fail("FAIL(correctness)", "an empty sample set should give an empty list")

try:
    run_inline(GATE_SOURCE, [Sample("P-bad", {"ph": 7.0})])
except MissingChannel:
    pass
except Exception as exc:
    fail("FAIL(correctness)", "missing channel raised %r" % exc)
else:
    fail("FAIL(correctness)", "a missing channel should propagate")

try:
    run_inline("wobble ph\n", gate_samples[:1])
except compiler.ProtocolError:
    pass
except Exception as exc:
    fail("FAIL(correctness)", "bad protocol text raised %r" % exc)
else:
    fail("FAIL(correctness)", "bad protocol text should propagate")

# ----------------------------------------------------------------- efficiency
work_samples = panels(PANEL_COUNT, WORK_SOURCE)

calls = [0]
original = compiler.tokenize


def counted(source):
    calls[0] += 1
    return original(source)


compiler.tokenize = counted
try:
    observed = run_inline(WORK_SOURCE, work_samples)
finally:
    compiler.tokenize = original

reference = expected(WORK_SOURCE, work_samples)
if [v.grade for v in observed] != [v.grade for v in reference]:
    fail("FAIL(correctness)", "the measured run disagrees with the reference")

count = calls[0]
print("samples: %d" % PANEL_COUNT)
print("protocol builds on first use: %d" % count)
print("threshold: <= %d" % THRESHOLD)

if count <= THRESHOLD:
    print("PASS(efficient)")
    raise SystemExit(0)
print("FAIL(regressed)")
raise SystemExit(1)
