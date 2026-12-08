"""Grader for orchard-segment-draw-labels.

Run with `python3 oracle.py` from the repository root.
"""

import re
import subprocess
import sys


def emit(verdict, note=""):
    if note:
        print(note)
    print(verdict)
    raise SystemExit(0)


def make_block(depth=8, fanout=2):
    from orchard.network import Node

    def build(key, level):
        if level == 0:
            kind = "header"
        elif level == depth - 1:
            kind = "lateral"
        else:
            kind = "branch"
        node = Node(
            key=key,
            kind=kind,
            emitters=2 + (level * 3 + len(key)) % 5,
            emitter_rate=110.0 + ((level * 7) % 4) * 15.0,
            elevation=float((level * 2 + len(key)) % 9),
        )
        if level < depth - 1:
            for index in range(fanout):
                node.children.append(build("%s.%d" % (key, index), level + 1))
        return node

    return build("root", 0)


LINE = re.compile(
    r"^( *)(header|branch|lateral) (\S+) \[(\d+\.\d) L/min\] (single|staged x\d+)$"
)

CAPACITY = 400.0


def main():
    # ---- functional gate -------------------------------------------------
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        emit("FAIL(correctness)", "package tests failed:\n" + proc.stderr[-3000:])

    try:
        from orchard import hydraulics, plan as plan_mod, render, staging
    except Exception as exc:  # pragma: no cover
        emit("FAIL(correctness)", "import failed: %r" % (exc,))

    root = make_block()
    expected_draws = hydraulics.survey(root)
    total_nodes = len(expected_draws)
    order = [node for node in root.walk()]

    try:
        plan = plan_mod.build_plan(root, CAPACITY)
        lines = render.render_plan(plan)
    except Exception as exc:
        emit("FAIL(correctness)", "render_plan raised: %r" % (exc,))

    if not isinstance(lines, list):
        emit("FAIL(correctness)", "render_plan no longer returns a list")
    if len(lines) != total_nodes:
        emit(
            "FAIL(correctness)",
            "expected %d lines, got %d" % (total_nodes, len(lines)),
        )

    for line, node in zip(lines, order):
        match = LINE.match(line)
        if not match:
            emit("FAIL(correctness)", "line does not carry a draw label: %r" % (line,))
        pad, kind, key, figure, tail = match.groups()
        depth = node.key.count(".")
        if pad != "  " * depth:
            emit("FAIL(correctness)", "indentation changed on %r" % (line,))
        if kind != node.kind or key != node.key:
            emit("FAIL(correctness)", "label changed on %r" % (line,))
        want_figure = "%.1f" % expected_draws[node.key]
        if figure != want_figure:
            emit(
                "FAIL(correctness)",
                "draw for %s should be %s, got %s" % (node.key, want_figure, figure),
            )
        stages = staging.stages_for(node, expected_draws, CAPACITY)
        want_tail = "staged x%d" % stages if stages > 1 else "single"
        if tail != want_tail:
            emit("FAIL(correctness)", "staging tail changed on %r" % (line,))

    joined = render.render_text(plan_mod.build_plan(root, CAPACITY))
    if joined != "\n".join(render.render_plan(plan_mod.build_plan(root, CAPACITY))):
        emit("FAIL(correctness)", "render_text no longer joins render_plan")

    # ---- cost gate -------------------------------------------------------
    calls = [0]
    original = hydraulics.node_draw

    def counted(node):
        calls[0] += 1
        return original(node)

    hydraulics.node_draw = counted
    try:
        fresh = make_block()
        calls[0] = 0
        measured_plan = plan_mod.build_plan(fresh, CAPACITY)
        render.render_plan(measured_plan)
        observed = calls[0]
    finally:
        hydraulics.node_draw = original

    threshold = 2 * total_nodes
    print("nodes: %d" % total_nodes)
    print("node_draw calls: %d" % observed)
    print("threshold: %d" % threshold)

    if observed <= threshold:
        emit("PASS(efficient)")
    emit("FAIL(regressed)")


main()
