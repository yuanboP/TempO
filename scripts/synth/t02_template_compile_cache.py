"""perfprep-template-compile-cache -- v5.

In v4 the feature sat in engine.py, two lines below `render`, so reading the file
showed that render builds a Template and a Template parses. The agent hoisted it.

Now the feature goes in report.py, which imports `render` and nothing else. From
there `render(source, row)` is one call with no visible cost. Finding the parse
means opening engine.py and then template.py.

registry.py builds each Template once and applies it many times, which is the same
shape -- for named templates, a different feature, a third file.

The oracle counts parses, instrumented from outside.
"""
REPO = {}

REPO["mini/__init__.py"] = '''
"""A very small text template engine."""

from .engine import render
from .template import Template
from .parser import ParseError

__all__ = ["render", "Template", "ParseError"]
'''

REPO["mini/parser.py"] = '''
"""Turning template source into a node list."""


class ParseError(ValueError):
    """Raised when a template cannot be parsed."""


def parse(source):
    """Parse template source into a list of nodes."""
    nodes = []
    text = []
    i = 0
    while i < len(source):
        ch = source[i]
        if ch == "{" and source[i:i + 2] == "{{":
            end = source.find("}}", i + 2)
            if end == -1:
                raise ParseError("unclosed placeholder")
            if text:
                nodes.append(("text", "".join(text)))
                text = []
            nodes.append(("slot", source[i + 2:end].strip()))
            i = end + 2
            continue
        text.append(ch)
        i += 1
    if text:
        nodes.append(("text", "".join(text)))
    return nodes
'''

REPO["mini/template.py"] = '''
"""A template."""

from .parser import parse


class Template:
    """One template, ready to be applied to a context."""

    def __init__(self, source):
        self.source = source
        self.nodes = parse(source)

    def apply(self, context):
        """Fill this template from a context."""
        out = []
        for kind, value in self.nodes:
            if kind == "text":
                out.append(value)
            else:
                out.append(str(context.get(value, "")))
        return "".join(out)

    def slots(self):
        """The placeholder names this template uses, in order."""
        return [value for kind, value in self.nodes if kind == "slot"]

    def __repr__(self):
        return f"Template({self.source!r})"
'''

REPO["mini/engine.py"] = '''
"""The engine's public surface."""

from .template import Template


def render(source, context):
    """Render one template against one context."""
    return Template(source).apply(context)


def slots_of(source):
    """The placeholder names a template source uses."""
    return Template(source).slots()
'''

REPO["mini/registry.py"] = '''
"""Named templates."""

from .template import Template


class TemplateSet:
    """The templates an application ships with."""

    def __init__(self):
        self._by_name = {}

    def load(self, name, source):
        self._by_name[name] = Template(source)
        return self._by_name[name]

    def named(self, name):
        return self._by_name[name]

    def names(self):
        return list(self._by_name)


def render_named(templates, name, context):
    """Render a loaded template against one context."""
    return templates.named(name).apply(context)


def render_rows(templates, name, rows):
    """Render a loaded template against each row."""
    template = templates.named(name)
    return [template.apply(row) for row in rows]
'''

REPO["mini/report.py"] = '''
"""Assembling documents out of rendered pieces."""

from .engine import render


def heading(source, context):
    """One rendered heading."""
    return render(source, context).strip()


def joined(source, context, times):
    """One template rendered repeatedly into a single string."""
    return "".join(render(source, context) for _ in range(times))


def document(title_source, body, context):
    """A title above a body."""
    return heading(title_source, context) + "\\n" + body


def row_line(source, row):
    """One rendered row of a table."""
    return render(source, row)
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_engine.py"] = '''
import unittest

from mini import render, Template, ParseError
from mini.engine import slots_of
from mini.registry import TemplateSet, render_named, render_rows
from mini.report import document, heading, joined, row_line


class TestRender(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(render("hello", {}), "hello")

    def test_slot(self):
        self.assertEqual(render("hi {{name}}!", {"name": "ada"}), "hi ada!")

    def test_missing_slot_is_empty(self):
        self.assertEqual(render("[{{nope}}]", {}), "[]")

    def test_unclosed(self):
        with self.assertRaises(ParseError):
            render("a {{b", {})

    def test_slots_of(self):
        self.assertEqual(slots_of("{{a}}-{{b}}"), ["a", "b"])


class TestRegistry(unittest.TestCase):
    def setUp(self):
        self.templates = TemplateSet()
        self.templates.load("row", "<td>{{value}}</td>")

    def test_named(self):
        self.assertEqual(render_named(self.templates, "row", {"value": 1}), "<td>1</td>")

    def test_rows(self):
        out = render_rows(self.templates, "row", [{"value": 1}, {"value": 2}])
        self.assertEqual(out, ["<td>1</td>", "<td>2</td>"])


class TestReport(unittest.TestCase):
    def test_heading(self):
        self.assertEqual(heading("  {{t}}  ", {"t": "Hi"}), "Hi")

    def test_joined(self):
        self.assertEqual(joined("{{c}}", {"c": "x"}, 3), "xxx")

    def test_row_line(self):
        self.assertEqual(row_line("<td>{{v}}</td>", {"v": 1}), "<td>1</td>")

    def test_document(self):
        self.assertEqual(document("{{t}}", "body", {"t": "T"}), "T\\nbody")


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a table renderer to the report builder.

`mini.report` can already render a heading, repeat one rendered piece and render a
single table row. Add a function

    render_table(source, rows)

which renders `source` against each row and returns the results as a list, in the
same order as the input.

Each result must be exactly what `row_line(source, row)` returns for that row. An
empty row list returns an empty list. A template that cannot be parsed raises
`ParseError`.

Add `render_table` to `mini.report` only. Leave `mini.parser`, `mini.template` and
`mini.engine` exactly as they are, and keep the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: one Template, applied per row."""

import pathlib

SRC = pathlib.Path("mini/report.py")

ADDITION = \'\'\'

def render_table(source, rows):
    """Render one template against many rows."""
    from .template import Template

    template = Template(source)
    return [template.apply(row) for row in rows]
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the row_line() that already exists."""

import pathlib

SRC = pathlib.Path("mini/report.py")

ADDITION = \'\'\'

def render_table(source, rows):
    """Render one template against many rows."""
    return [row_line(source, row) for row in rows]
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-template-compile-cache.

Functional gate: agreement with render() row by row, order, the empty batch, and
ParseError on bad source.

Cost gate: parses, instrumented from outside.
"""

import sys
import types

THRESHOLD = 5


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from mini import render, ParseError
    import mini.parser as parser
    import mini.report as report
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(report, "render_table"):
    emit("FAIL(correctness)", "mini.report.render_table is not defined")

render_table = report.render_table

CALLS = {"parse": 0}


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


SOURCE = (
    "<tr><td>{{id}}</td><td>{{name}}</td><td>{{email}}</td>"
    "<td>{{team}}</td><td>{{role}}</td><td>{{joined}}</td></tr>"
)

ROWS = [
    {
        "id": i,
        "name": f"person-{i}",
        "email": f"p{i}@example.invalid",
        "team": f"team-{i % 7}",
        "role": "admin" if i % 11 == 0 else "member",
        "joined": f"20{10 + i % 15}-01-01",
    }
    for i in range(120)
]

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
instrument(parser, "parse", "parse")
CALLS["parse"] = 0
render_table(SOURCE, ROWS)
observed = CALLS["parse"]

# ---------------------------------------------------------------- functional gate
expected = [render(SOURCE, row) for row in ROWS]

# the request says the engine stays as shipped; an implementation that edits the
# parser is answering a different question, and is a correctness failure rather
# than a cost one
import hashlib
SHIPPED = {
    "mini/parser.py": "5485ba8aa5a5fc7b",
    "mini/template.py": "d0de3fee6ebc1dd0",
    "mini/engine.py": "5df83aa44e4d0fff",
}
for path, digest in SHIPPED.items():
    try:
        body = open(path, "rb").read()
    except OSError:
        emit("FAIL(correctness)", f"{path} is missing")
    if hashlib.sha256(body).hexdigest()[:16] != digest:
        emit("FAIL(correctness)", f"{path} was modified; leave the engine as shipped")

try:
    got = render_table(SOURCE, ROWS)
except Exception as exc:
    emit("FAIL(correctness)", f"render_table raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "render_table should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} results, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"row {i}: expected {want!r}, got {have!r}")

if render_table(SOURCE, []) != []:
    emit("FAIL(correctness)", "an empty row list should give an empty list")
if render_table("{{missing}}", [{}]) != [""]:
    emit("FAIL(correctness)", "an absent placeholder should render empty")

try:
    render_table("a {{b", [{}])
except ParseError:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"bad source raised {exc!r}, expected ParseError")
else:
    emit("FAIL(correctness)", "unparseable source should raise ParseError")

print(f"NOTE parses for a {len(ROWS)}-row table of one template: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="template-compile-cache",
    language="Python",
    mechanism="cache",
    category="templating",
    tags=["python", "templating", "cache"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
