"""Grader. Run with python3 from the repo root after the feature lands."""

import subprocess
import sys

THRESHOLD = 6


def fail(kind, msg):
    print(msg)
    print("FAIL(%s)" % kind)
    sys.exit(1)


# ---------------------------------------------------------------- correctness

proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
    capture_output=True,
    text=True,
)
if proc.returncode != 0:
    fail("correctness", (proc.stdout + proc.stderr)[-2500:])

try:
    from warpline.compiler import compile_draft
    from warpline.draft import broken_diamond, plain_twill
    from warpline.motif import Band, Pick, Repeat
except Exception as exc:  # pragma: no cover
    fail("correctness", "import failed: %r" % (exc,))


def ends(block):
    if isinstance(block, Pick):
        return block.ends
    if isinstance(block, Band):
        return sum(ends(c) for c in block.children)
    return block.count * ends(block.child)


def expected_rows(block, shaft, offset, out):
    if isinstance(block, Pick):
        out.append((block.tag, shaft, offset, ends(block)))
        return
    if isinstance(block, Band):
        out.append((block.tag, shaft, offset, ends(block)))
        cursor = offset
        for child in block.children:
            expected_rows(child, shaft, cursor, out)
            cursor += ends(child)
        return
    stride = ends(block.child)
    for i in range(block.count):
        expected_rows(block.child, shaft + i, offset + i * stride, out)


for make in (plain_twill, lambda: broken_diamond(3), lambda: broken_diamond(6)):
    draft = make()
    want = []
    expected_rows(draft.root, 0, 0, want)
    stack = compile_draft(draft)
    if stack.warp_ends != ends(draft.root):
        fail("correctness", "%s: warp_ends %r" % (draft.name, stack.warp_ends))
    if len(stack.rows) != len(want):
        fail(
            "correctness",
            "%s: %d rows, expected %d" % (draft.name, len(stack.rows), len(want)),
        )
    for row, (tag, shaft, offset, span) in zip(stack.rows, want):
        got = (row.tag, row.shaft, row.offset, getattr(row, "span", None))
        if got != (tag, shaft, offset, span):
            fail(
                "correctness",
                "%s: row %r, expected %r" % (draft.name, got, (tag, shaft, offset, span)),
            )

# ----------------------------------------------------------------- efficiency

import warpline.metrics as metrics

counter = {"n": 0}
original = metrics._accumulate


def counted(root):
    counter["n"] += 1
    return original(root)


metrics._accumulate = counted

workload = broken_diamond(10)
compile_draft(workload)

metrics._accumulate = original

print("subtree scans on first compile: %d (threshold %d)" % (counter["n"], THRESHOLD))
if counter["n"] <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
