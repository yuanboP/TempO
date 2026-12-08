"""Grading script for the reed-overrun feature.

Run from the repository root:  python3 oracle.py
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

THRESHOLD = 6


def fail(kind, message):
    print("reason: %s" % message)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


# --------------------------------------------------------------------------
# workloads
# --------------------------------------------------------------------------

def build_tree(Block, prefix, depth, breadth, seed):
    """A deterministic block tree: ``breadth`` children per level."""
    if depth == 0:
        return Block(
            "%s_t%d" % (prefix, seed % 97),
            threads=2 + (seed % 7),
            shafts=(1 + seed % 4, 1 + (seed + 2) % 4),
            repeat=1 + (seed % 3),
        )
    kids = []
    for i in range(breadth):
        kids.append(
            build_tree(Block, "%s%d" % (prefix, i), depth - 1, breadth, seed * 5 + i + 1)
        )
    return Block("%s_g" % prefix, repeat=1 + (seed % 2), children=tuple(kids))


def reference_span(block):
    acc = block.threads
    for child in block.children:
        acc += reference_span(child)
    return acc * block.repeat


def reference_overruns(block, reed_width, prefix=None):
    prefix = block.name if prefix is None else prefix
    out = []
    span = reference_span(block)
    if span > reed_width:
        out.append((prefix, span))
    for child in block.children:
        out.extend(reference_overruns(child, reed_width, prefix + "." + child.name))
    return out


# --------------------------------------------------------------------------
# stage 1 -- correctness
# --------------------------------------------------------------------------

try:
    import loomdraft
    from loomdraft import Block, Draft, compile_draft, measure_span
except Exception as exc:  # noqa: BLE001
    fail("correctness", "the package does not import: %r" % (exc,))

suite = unittest.defaultTestLoader.discover(start_dir="tests", top_level_dir=".")
result = unittest.TextTestRunner(verbosity=0, stream=open(os.devnull, "w")).run(suite)
if not result.wasSuccessful():
    fail("correctness", "the package's own tests no longer pass")

GATE_REED = 90
gate_root = build_tree(Block, "g", 3, 3, 4)
gate_draft = Draft("gate", gate_root)

try:
    gate_plan = compile_draft(gate_draft, reed_width=GATE_REED)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "compile_draft raised: %r" % (exc,))

if not hasattr(gate_plan, "overruns"):
    fail("correctness", "the plan has no 'overruns'")

try:
    observed = [(o.path, o.span) for o in gate_plan.overruns]
except Exception as exc:  # noqa: BLE001
    fail("correctness", "overrun entries need .path and .span: %r" % (exc,))

expected = reference_overruns(gate_root, GATE_REED)
if observed != expected:
    fail(
        "correctness",
        "overruns wrong: expected %d entries %r, got %d entries %r"
        % (len(expected), expected[:4], len(observed), observed[:4]),
    )

if gate_plan.beam != reference_span(gate_root):
    fail("correctness", "beam width changed")
if gate_plan.depth != 4:
    fail("correctness", "depth changed")
if len(gate_plan.picks) != 27:
    fail("correctness", "pick count changed")
if len(gate_plan.sections) != 3:
    fail("correctness", "section count changed")
if not gate_plan.load:
    fail("correctness", "shaft load is empty")

empty_root = build_tree(Block, "e", 1, 2, 1)
empty_plan = compile_draft(Draft("empty", empty_root), reed_width=10 ** 9)
if tuple(empty_plan.overruns) != ():
    fail("correctness", "a reed wider than the draft must report no overruns")

tight_plan = compile_draft(Draft("tight", empty_root), reed_width=0)
if len(tight_plan.overruns) != len(list(loomdraft.paths(empty_root))):
    fail("correctness", "a zero-width reed must report every block")

# --------------------------------------------------------------------------
# stage 2 -- the count, taken on the workload's first compile
# --------------------------------------------------------------------------

calls = {"n": 0}
real = measure_span


def counted(block):
    calls["n"] += 1
    return real(block)


patched = 0
for name in list(sys.modules):
    if name == "loomdraft" or name.startswith("loomdraft."):
        mod = sys.modules[name]
        if getattr(mod, "measure_span", None) is real:
            setattr(mod, "measure_span", counted)
            patched += 1
if patched == 0:
    fail("correctness", "could not instrument the package")

work_root = build_tree(Block, "w", 3, 5, 7)
work_draft = Draft("workload", work_root)
blocks = len(list(loomdraft.paths(work_root)))

work_plan = compile_draft(work_draft, reed_width=140)
count = calls["n"]

if [(o.path, o.span) for o in work_plan.overruns] != reference_overruns(work_root, 140):
    fail("correctness", "overruns wrong on the workload draft")

print("blocks in workload draft: %d" % blocks)
print("observed count: %d" % count)
print("threshold: %d" % THRESHOLD)

if count <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
