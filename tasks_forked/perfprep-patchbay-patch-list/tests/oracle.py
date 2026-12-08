#!/usr/bin/env python3
"""Oracle for patchbay-patch-list.

Run from the repository root:  python3 oracle.py
"""

import os
import subprocess
import sys

THRESHOLD = 4

GATE = """
from patchbay.rack import Jack, Module, Rack
from patchbay.routing import apply_patch_list, Cable

modules = [
    Module(0, 'osc', (
        Jack('OSC Saw', 'out', 'audio'),
        Jack('OSC FM', 'in', 'cv'),
        Jack('OSC Sync', 'in', 'gate'),
    )),
    Module(1, 'filter', (
        Jack('VCF In', 'in', 'audio'),
        Jack('VCF Out', 'out', 'audio'),
        Jack('VCF Cutoff', 'in', 'cv'),
    )),
    Module(2, 'lfo', (
        Jack('LFO Tri', 'out', 'cv'),
        Jack('LFO Gate', 'out', 'gate'),
    )),
    Module(3, 'mixer', (
        Jack('Main L', 'in', 'audio'),
        Jack('Main R', 'in', 'audio'),
    )),
]
rack = Rack('gate', modules, revision=5)

entries = [
    ('OSC Saw', 'VCF In'),
    ('LFO Tri', 'VCF Cutoff'),
    ('tape out', 'Main L'),
    ('LFO Tri', 'tape in'),
    ('VCF In', 'Main L'),
    ('VCF Out', 'LFO Tri'),
    ('LFO Tri', 'Main L'),
    ('VCF Out', 'VCF In'),
    ('  vcf   OUT ', 'MAIN r'),
]
report = apply_patch_list(rack, entries)

cables = list(report.cables)
expected = [Cable('osc saw', 'vcf in'), Cable('lfo tri', 'vcf cutoff'),
            Cable('vcf out', 'main r')]
assert cables == expected, 'cables: %r' % (cables,)

skipped = [tuple(item) for item in report.skipped]
want = [(2, 'unknown-source'), (3, 'unknown-sink'), (4, 'direction'),
        (5, 'direction'), (6, 'signal'), (7, 'occupied')]
assert skipped == want, 'skipped: %r' % (skipped,)

empty = apply_patch_list(rack, [])
assert list(empty.cables) == [], empty.cables
assert list(empty.skipped) == [], empty.skipped

# A rejected entry does not reserve its sink.
retry = apply_patch_list(rack, [('LFO Tri', 'Main L'), ('OSC Saw', 'Main L')])
assert list(retry.cables) == [Cable('osc saw', 'main l')], retry.cables
assert [tuple(i) for i in retry.skipped] == [(0, 'signal')], retry.skipped

assert rack.slot_count() == 4
print('GATE-OK')
"""

MEASURE = """
import patchbay.tables as tables

_real = tables.build_jack_table
hits = [0]


def counted(rack):
    hits[0] += 1
    return _real(rack)


tables.build_jack_table = counted

from patchbay.rack import Jack, Module, Rack
from patchbay.routing import apply_patch_list

modules = []
for i in range(12):
    jacks = []
    for j in range(4):
        jacks.append(Jack('m%d out %d' % (i, j), 'out', 'audio'))
        jacks.append(Jack('m%d in %d' % (i, j), 'in', 'audio'))
    modules.append(Module(i, 'mod%d' % i, tuple(jacks)))
rack = Rack('bench', modules, revision=11)

entries = []
for i in range(12):
    for j in range(4):
        entries.append(('m%d out %d' % (i, j), 'm%d in %d' % ((i + 1) % 12, j)))

report = apply_patch_list(rack, entries)
assert len(list(report.cables)) == 48, len(list(report.cables))
assert list(report.skipped) == [], report.skipped
print('COUNT=%d' % hits[0])
"""


def run(code):
    return subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        cwd=os.getcwd(),
    )


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    suite = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        capture_output=True,
        text=True,
        cwd=os.getcwd(),
    )
    if suite.returncode != 0:
        fail("correctness", "existing test suite failed:\n" + suite.stdout + suite.stderr)

    gate = run(GATE)
    if gate.returncode != 0 or "GATE-OK" not in gate.stdout:
        fail("correctness", "behaviour gate failed:\n" + gate.stdout + gate.stderr)

    measured = run(MEASURE)
    if measured.returncode != 0 or "COUNT=" not in measured.stdout:
        fail("correctness", "workload failed:\n" + measured.stdout + measured.stderr)

    count = int(measured.stdout.split("COUNT=")[1].split()[0])
    print("jack table builds during the first patch list: %d" % count)
    print("threshold: %d" % THRESHOLD)
    if count <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
