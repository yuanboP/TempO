"""Grader for the draft outline feature."""

import os
import sys

sys.path.insert(0, os.getcwd())

RINGS = 14


def fail(kind, detail):
    print("detail: " + detail)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


try:
    from loom import blocks, drafts, layout, report, span
except Exception as exc:  # noqa: BLE001
    fail("correctness", "package does not import: %r" % (exc,))

# ---------------------------------------------------------------- correctness

if not hasattr(report, "outline"):
    fail("correctness", "loom.report.outline is missing")

WIDE = [
    "band 28/40",
    "  motif:selvage 2/40",
    "  mirror 24/40",
    "    repeat*3 12/40",
    "      motif:twill 4/40",
    "  motif:selvage 2/40",
]

NARROW = [
    "band 28/20 !",
    "  motif:selvage 2/20",
    "  mirror 24/20 !",
    "    repeat*3 12/20",
    "      motif:twill 4/20",
    "  motif:selvage 2/20",
]

PLAIN = [
    "band 6/8",
    "  motif:ground 4/8",
    "  motif:pick 2/8",
]

for draft_width, expected in ((40, WIDE), (20, NARROW)):
    draft = drafts.twill()
    draft.width = draft_width
    try:
        got = list(report.outline(draft))
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "outline raised on twill@%d: %r" % (draft_width, exc))
    if got != expected:
        fail(
            "correctness",
            "twill@%d outline was %r, expected %r" % (draft_width, got, expected),
        )

try:
    got = list(report.outline(drafts.plain()))
except Exception as exc:  # noqa: BLE001
    fail("correctness", "outline raised on plain: %r" % (exc,))
if got != PLAIN:
    fail("correctness", "plain outline was %r, expected %r" % (got, PLAIN))

nested = drafts.medallion(3)
try:
    got = list(report.outline(nested))
except Exception as exc:  # noqa: BLE001
    fail("correctness", "outline raised on medallion(3): %r" % (exc,))

expected_blocks = list(blocks.walk(nested.root))
if len(got) != len(expected_blocks):
    fail(
        "correctness",
        "medallion(3) outline has %d lines, expected one per block (%d)"
        % (len(got), len(expected_blocks)),
    )
table = span.SpanTable(nested.root)
for line, block in zip(got, expected_blocks):
    depth_marks = (len(line) - len(line.lstrip(" "))) // 2
    body = line.strip()
    value = table.of(block)
    want = "%s %d/%d" % (blocks.label(block), value, nested.width)
    if value > nested.width:
        want += " !"
    if body != want:
        fail("correctness", "medallion(3) line %r, expected %r" % (body, want))

if report.summary(drafts.plain()) != "plain: 6 threads on 8, 2 motifs":
    fail("correctness", "report.summary changed")
if report.notes(drafts.twill()) != ["twill", "four shaft"]:
    fail("correctness", "report.notes changed")
if [p.used for p in layout.plan_passes(drafts.plain())] != [6]:
    fail("correctness", "layout.plan_passes changed")

# ------------------------------------------------------------------- workload

calls = [0]
original = span.fold_span


def counted(block, child_spans):
    calls[0] += 1
    return original(block, child_spans)


span.fold_span = counted

workload = drafts.medallion(RINGS)
node_count = sum(1 for _ in blocks.walk(workload.root))
calls[0] = 0
report.outline(workload)
observed = calls[0]

span.fold_span = original

threshold = node_count * 3
print("blocks in the workload draft: %d" % node_count)
print("observed: %d" % observed)
print("threshold: %d" % threshold)

if observed <= threshold:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
    raise SystemExit(1)
