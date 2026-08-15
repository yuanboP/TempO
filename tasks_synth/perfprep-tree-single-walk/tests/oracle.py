
"""Oracle for perfprep-tree-single-walk.

Functional gate: every key must equal what the existing report function returns,
plus the empty document.

Cost gate: walk steps, instrumented from outside.
"""

import sys
import types

THRESHOLD = 1500


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from docproc import Node, parse
    import docproc.nodes as nodes
    import docproc.report as report
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(report, "summary"):
    emit("FAIL(correctness)", "docproc.report.summary is not defined")

summary = report.summary

CALLS = {"step": 0}


def instrument(module, attribute, key):
    """Wrap a module function, rebinding everyone who imported it by name."""
    original = getattr(module, attribute)

    def wrapper(*args, **kwargs):
        CALLS[key] += 1
        return original(*args, **kwargs)

    setattr(module, attribute, wrapper)
    for loaded in list(sys.modules.values()):
        if isinstance(loaded, types.ModuleType) and getattr(loaded, attribute, None) is original:
            setattr(loaded, attribute, wrapper)


def build_lines():
    lines = []
    for section in range(30):
        lines.append(f"# Section {section}")
        for sub in range(4):
            lines.append(f"## Part {section}.{sub}")
            for para in range(5):
                lines.append(f"paragraph {para} of part {section}.{sub} with several words")
    return lines


LINES = build_lines()
TREE = parse(LINES)

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
instrument(nodes, "visit", "step")
CALLS["step"] = 0
summary(parse(LINES))
observed = CALLS["step"]

# ---------------------------------------------------------------- functional gate
expected = {
    "headings": report.headings_in(TREE),
    "headings_n": report.count_of(TREE, "heading"),
    "texts_n": report.count_of(TREE, "text"),
    "words": report.words_in(TREE),
    "depth": report.deepest(TREE),
    "longest": report.longest_text(TREE),
}

try:
    got = summary(TREE)
except Exception as exc:
    emit("FAIL(correctness)", f"summary raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "summary should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", f"expected keys {sorted(expected)}, got {sorted(got)}")
for key, want in expected.items():
    if got[key] != want:
        emit("FAIL(correctness)", f"{key}: expected {want!r}, got {got[key]!r}")

if expected["depth"] < 3 or expected["headings_n"] < 10:
    emit("FAIL(correctness)", "the workload should be a deep, many-headed document")

empty = summary(Node("document"))
if empty["headings"] != [] or empty["headings_n"] != 0 or empty["texts_n"] != 0:
    emit("FAIL(correctness)", "an empty document should report nothing")
if empty["depth"] != 0 or empty["longest"] != "" or empty["words"] != 0:
    emit("FAIL(correctness)", "an empty document should report zero depth and no words")

print(f"NOTE walk steps for one summary of a {len(LINES)}-line document: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
