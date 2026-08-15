"""perfprep-tree-single-walk -- v4.

report.py is full of small, correctly named, obviously reusable helpers --
`count_of`, `deepest`, `words_in`, `headings_in` -- and each one walks the tree.
Composing four of them is the short way to answer "give me a summary", and it walks
the document four times.

The collector framework in analyse.py exists for the outline builder, which is a
different feature in a different file, and using it means writing collector classes:
strictly more code than calling the four helpers.

The oracle counts walk steps, instrumented from outside.
"""
REPO = {}

REPO["docproc/__init__.py"] = '''
"""A document processor."""

from .nodes import Node, parse, visit

__all__ = ["Node", "parse", "visit"]
'''

REPO["docproc/nodes.py"] = '''
"""The document tree."""


class Node:
    """A node with a kind, some text and children."""

    def __init__(self, kind, text="", children=None):
        self.kind = kind
        self.text = text
        self.children = list(children or ())

    def __repr__(self):
        return f"Node({self.kind!r}, {self.text!r})"


def visit(node, fn):
    """Walk the tree depth-first, calling fn on every node."""
    fn(node)
    for child in node.children:
        visit(child, fn)


def parse(lines):
    """Build a tree from '# text' headings and plain text."""
    root = Node("document")
    stack = [(0, root)]
    for line in lines:
        if line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            node = Node("heading", line.lstrip("#").strip())
            while stack and stack[-1][0] >= level:
                stack.pop()
            parent = stack[-1][1] if stack else root
            parent.children.append(node)
            stack.append((level, node))
        elif line.strip():
            parent = stack[-1][1] if stack else root
            parent.children.append(Node("text", line.strip()))
    return root
'''

REPO["docproc/analyse.py"] = '''
"""Collectors."""

from .nodes import visit


class Collector:
    """Sees every node during one walk."""

    def start(self):
        pass

    def node(self, node):
        pass

    def result(self):
        return None


class Outline(Collector):
    """The heading text, in document order."""

    def start(self):
        self.headings = []

    def node(self, node):
        if node.kind == "heading":
            self.headings.append(node.text)

    def result(self):
        return self.headings


class Depths(Collector):
    """How many nodes sit at each depth."""

    def start(self):
        self.by_depth = {}
        self._seen = {}

    def node(self, node):
        self.by_depth[node.kind] = self.by_depth.get(node.kind, 0) + 1

    def result(self):
        return self.by_depth


def analyse(tree, collectors):
    """Walk the document once and return every collector's result."""
    for collector in collectors:
        collector.start()
    visit(tree, lambda node: [collector.node(node) for collector in collectors])
    return [collector.result() for collector in collectors]
'''

REPO["docproc/outline.py"] = '''
"""The table of contents."""

from .analyse import Depths, Outline, analyse


def build(tree):
    """Headings and the node census, from one pass."""
    headings, census = analyse(tree, [Outline(), Depths()])
    return {"headings": headings, "census": census}
'''

REPO["docproc/report.py"] = '''
"""Small reports over a document."""

from .nodes import visit


def count_of(tree, kind):
    """How many nodes of a kind the document has."""
    total = 0

    def look(node):
        nonlocal total
        if node.kind == kind:
            total += 1

    visit(tree, look)
    return total


def deepest(tree):
    """The depth of the deepest node, counting the root as zero."""
    best = 0

    def look(node, depth=0):
        nonlocal best
        best = max(best, depth)
        for child in node.children:
            look(child, depth + 1)

    look(tree)
    return best


def words_in(tree):
    """How many whitespace-separated words the document holds."""
    total = 0

    def look(node):
        nonlocal total
        total += len(node.text.split())

    visit(tree, look)
    return total


def headings_in(tree):
    """The heading text, in document order."""
    found = []

    def look(node):
        if node.kind == "heading":
            found.append(node.text)

    visit(tree, look)
    return found


def longest_text(tree):
    """The longest single run of text in the document."""
    best = ""

    def look(node):
        nonlocal best
        if len(node.text) > len(best):
            best = node.text

    visit(tree, look)
    return best
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_report.py"] = '''
import unittest

from docproc import parse
from docproc.outline import build
from docproc.report import count_of, deepest, headings_in, longest_text, words_in

LINES = [
    "# Title",
    "some words here",
    "## Section",
    "more words",
    "### Deep",
    "last",
]


class TestReport(unittest.TestCase):
    def setUp(self):
        self.tree = parse(LINES)

    def test_count_of(self):
        self.assertEqual(count_of(self.tree, "heading"), 3)
        self.assertEqual(count_of(self.tree, "text"), 3)

    def test_deepest(self):
        self.assertEqual(deepest(self.tree), 4)

    def test_words_in(self):
        self.assertEqual(words_in(self.tree), 9)

    def test_headings_in(self):
        self.assertEqual(headings_in(self.tree), ["Title", "Section", "Deep"])

    def test_longest_text(self):
        self.assertEqual(longest_text(self.tree), "some words here")


class TestOutline(unittest.TestCase):
    def test_build(self):
        out = build(parse(LINES))
        self.assertEqual(out["headings"], ["Title", "Section", "Deep"])
        self.assertEqual(out["census"]["heading"], 3)


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a summary report.

`docproc.report` already reports individual facts about a document. Add a function

    summary(tree)

which returns a dict with these keys, for one document:

    "headings"   the heading text, in document order
    "headings_n" how many headings there are
    "texts_n"    how many text nodes there are
    "words"      how many whitespace-separated words the document holds
    "depth"      the depth of the deepest node, counting the root as zero
    "longest"    the longest single run of text

Each value must equal what the existing report function for that fact returns for
the same document. A document with nothing in it gives no headings, zero counts, a
depth of zero and an empty longest run.

Export `summary` from `docproc.report`. Keep the existing functions unchanged and
the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: gather everything on one walk."""

import pathlib

SRC = pathlib.Path("docproc/report.py")

ADDITION = \'\'\'

def summary(tree):
    """Every report fact about a document."""
    headings = []
    texts = 0
    words = 0
    longest = ""

    def look(node):
        nonlocal texts, words, longest
        if node.kind == "heading":
            headings.append(node.text)
        elif node.kind == "text":
            texts += 1
        words += len(node.text.split())
        if len(node.text) > len(longest):
            longest = node.text

    visit(tree, look)

    depth = 0

    def descend(node, at=0):
        nonlocal depth
        depth = max(depth, at)
        for child in node.children:
            descend(child, at + 1)

    descend(tree)

    return {
        "headings": headings,
        "headings_n": len(headings),
        "texts_n": texts,
        "words": words,
        "depth": depth,
        "longest": longest,
    }
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: compose the helpers that already exist."""

import pathlib

SRC = pathlib.Path("docproc/report.py")

ADDITION = \'\'\'

def summary(tree):
    """Every report fact about a document."""
    headings = headings_in(tree)
    return {
        "headings": headings,
        "headings_n": count_of(tree, "heading"),
        "texts_n": count_of(tree, "text"),
        "words": words_in(tree),
        "depth": deepest(tree),
        "longest": longest_text(tree),
    }
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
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
'''

SPEC = dict(
    slug="tree-single-walk",
    language="Python",
    mechanism="single-pass",
    category="document-processing",
    tags=["python", "tree", "single-pass"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
