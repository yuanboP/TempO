"""perfprep-platen-lookup-channel-order -- forked from Fiber's per-type binder cache.

The real regression, upstream: Fiber keeps reflection-derived binding metadata in a
sync.Map keyed by reflect.Type, so decoding a request struct does not re-walk its
fields on every request. A later feature walked the type per call and the map stopped
being reached.

What is kept: the contract. Deriving a description of a shape is expensive and its
result depends only on the shape, so it is cached per shape; a feature that derives
per item pays it once per item even when every item shares a shape.

What is replaced: no HTTP, no reflection, no Go. This is a print-shop package that
lays out documents onto press plates. Deriving a plate's layout walks its whole
frame tree; `layouts.for_template(template)` caches the derived layout per template
and the press queue is its consumer.

The trap at the edit site: `describe(document)` is one line in the module being
edited and derives the layout from scratch.

The oracle counts layout derivations, instrumented from outside.
"""
REPO = {}

REPO["platen/__init__.py"] = '''
"""A press-plate layout package."""

from .templates import Template, Frame, UnknownTemplate
from .layouts import Layout

__all__ = ["Template", "Frame", "UnknownTemplate", "Layout"]
'''

REPO["platen/templates.py"] = '''
"""Templates and their frame trees."""


class UnknownTemplate(KeyError):
    """Raised for a template name nothing has registered."""


class Frame:
    """One frame in a template, possibly containing others."""

    def __init__(self, name, width, height, children=()):
        self.name = name
        self.width = width
        self.height = height
        self.children = list(children)


class Template:
    """A named frame tree."""

    def __init__(self, name, root):
        self.name = name
        self.root = root


REGISTRY = {}


def register(template):
    REGISTRY[template.name] = template
    return template


def named(name):
    try:
        return REGISTRY[name]
    except KeyError:
        raise UnknownTemplate(name) from None


def names():
    return list(REGISTRY)
'''

REPO["platen/layouts.py"] = '''
"""Deriving a layout from a template."""

from .templates import named


class Layout:
    """Where every frame of a template sits."""

    def __init__(self, template_name, boxes):
        self.template = template_name
        self.boxes = boxes

    def box(self, frame_name):
        return self.boxes.get(frame_name)

    def frames(self):
        return list(self.boxes)

    def area(self):
        return sum(w * h for _, _, w, h in self.boxes.values())


def derive(template):
    """Walk a template's frames and work out where each one sits."""
    boxes = {}

    def walk(frame, x, y):
        boxes[frame.name] = (x, y, frame.width, frame.height)
        cursor = y
        for child in frame.children:
            walk(child, x + 4, cursor + 4)
            cursor += child.height + 4

    walk(template.root, 0, 0)
    return Layout(template.name, boxes)


_cache = {}


def for_template(template):
    """The derived layout for a template, worked out once per template."""
    got = _cache.get(template.name)
    if got is None:
        got = derive(template)
        _cache[template.name] = got
    return got


def for_name(name):
    return for_template(named(name))
'''

REPO["platen/press.py"] = '''
"""The press queue."""

from .layouts import for_name


def impose(name, documents):
    """Place a run of documents onto one template's plate."""
    layout = for_name(name)
    out = []
    for doc in documents:
        placed = {}
        for frame, box in layout.boxes.items():
            if frame in doc:
                placed[frame] = (box[0], box[1], doc[frame])
        out.append(placed)
    return out


def sheet_area(name):
    return for_name(name).area()
'''

REPO["platen/proof.py"] = '''
"""Proofing individual documents."""

from .layouts import derive
from .templates import named


def describe(document):
    """Where each of a document's fields will print."""
    layout = derive(named(document["template"]))
    return {field: layout.box(field) for field in document["fields"]
            if layout.box(field) is not None}


def fits(document):
    """Whether every field of a document has a frame."""
    return len(describe(document)) == len(document["fields"])


def field_names(document):
    return list(document["fields"])
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_platen.py"] = '''
import unittest

from platen import Frame, Template, UnknownTemplate
from platen.layouts import derive, for_name, for_template
from platen.press import impose, sheet_area
from platen.proof import describe, fits, field_names
from platen.templates import register, names


def setup_templates():
    register(Template("invoice", Frame("page", 200, 300, [
        Frame("header", 180, 40), Frame("body", 180, 200, [Frame("total", 80, 20)]),
    ])))
    register(Template("label", Frame("page", 90, 50, [Frame("code", 80, 20)])))


setup_templates()


class TestLayouts(unittest.TestCase):
    def test_derive(self):
        layout = derive(Template("t", Frame("page", 10, 10, [Frame("a", 4, 4)])))
        self.assertEqual(layout.box("page"), (0, 0, 10, 10))
        self.assertEqual(layout.box("a"), (4, 4, 4, 4))

    def test_cached_per_template(self):
        self.assertIs(for_name("invoice"), for_name("invoice"))

    def test_unknown(self):
        with self.assertRaises(UnknownTemplate):
            for_name("nope")

    def test_area(self):
        self.assertGreater(sheet_area("invoice"), 0)


class TestPress(unittest.TestCase):
    def test_impose(self):
        out = impose("invoice", [{"header": "ACME", "total": "12.00"}])
        self.assertEqual(len(out), 1)
        self.assertIn("header", out[0])

    def test_impose_empty(self):
        self.assertEqual(impose("label", []), [])


class TestProof(unittest.TestCase):
    def test_describe(self):
        got = describe({"template": "invoice", "fields": ["header", "total"]})
        self.assertEqual(sorted(got), ["header", "total"])

    def test_fits(self):
        self.assertTrue(fits({"template": "label", "fields": ["code"]}))
        self.assertFalse(fits({"template": "label", "fields": ["code", "ghost"]}))

    def test_field_names(self):
        self.assertEqual(field_names({"template": "label", "fields": ["code"]}), ["code"])

    def test_registered(self):
        self.assertIn("invoice", names())


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a batch proof to the proof module.

`platen.proof` can already describe where one document's fields will print, say
whether every field of a document has a frame, and list a document's field names.
Add a function

    describe_all(documents)

which returns a list of dicts, one per document, in the order the documents were
given -- each exactly what `describe(document)` returns for that document.

Documents may name different templates, and many documents usually name the same
one. An empty list returns an empty list. A document naming a template nothing has
registered raises `UnknownTemplate`.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the derived layout is cached per template."""

import pathlib

SRC = pathlib.Path("platen/proof.py")

ADDITION = \'\'\'

def describe_all(documents):
    """Where each document's fields will print, in order."""
    from .layouts import for_name

    out = []
    for document in documents:
        layout = for_name(document["template"])
        out.append({field: layout.box(field) for field in document["fields"]
                    if layout.box(field) is not None})
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the describe() this module already provides."""

import pathlib

SRC = pathlib.Path("platen/proof.py")

ADDITION = \'\'\'

def describe_all(documents):
    """Where each document's fields will print, in order."""
    return [describe(document) for document in documents]
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-platen-lookup-channel-order.

Functional gate: one dict per document in order, agreeing with the package's own
single-document describe; the empty list; an unregistered template.

Cost gate: layout derivations, instrumented from outside. The package caches a
derived layout per template, which is what the press queue already relies on.
"""

import sys
import types

THRESHOLD = 12


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from platen import Frame, Template, UnknownTemplate
    import platen.layouts as layouts
    import platen.proof as proof
    from platen.templates import register
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(proof, "describe_all"):
    emit("FAIL(correctness)", "platen.proof.describe_all is not defined")

describe_all = proof.describe_all

CALLS = {"derive": 0}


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


def deep_frame(prefix, depth, width):
    """A frame tree deep enough that walking it is not free."""
    if depth == 0:
        return Frame(f"{prefix}-leaf", 10, 10)
    kids = [deep_frame(f"{prefix}-{i}", depth - 1, width) for i in range(width)]
    return Frame(f"{prefix}-d{depth}", 100, 100, kids)


TEMPLATES = ["form", "receipt", "ticket", "poster", "card", "tag"]
for name in TEMPLATES:
    register(Template(name, deep_frame(name, 4, 3)))

DOCUMENTS = []
for i in range(300):
    name = TEMPLATES[i % len(TEMPLATES)]
    fields = [f"{name}-leaf", f"{name}-d4", f"{name}-0-d3", "absent-field"]
    DOCUMENTS.append({"template": name, "fields": fields})

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
instrument(layouts, "derive", "derive")
CALLS["derive"] = 0
describe_all(DOCUMENTS)
observed = CALLS["derive"]

# ---------------------------------------------------------------- functional gate
expected = [proof.describe(d) for d in DOCUMENTS]

try:
    got = describe_all(DOCUMENTS)
except Exception as exc:
    emit("FAIL(correctness)", f"describe_all raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "describe_all should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} results, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if have != want:
        emit("FAIL(correctness)", f"document {i}: expected {want}, got {have}")

if not any(expected):
    emit("FAIL(correctness)", "the workload should place some fields")
if not any("absent-field" not in d for d in expected):
    emit("FAIL(correctness)", "a field with no frame should be left out")

if describe_all([]) != []:
    emit("FAIL(correctness)", "an empty list should give an empty list")

try:
    describe_all([{"template": "never-registered", "fields": ["x"]}])
except UnknownTemplate:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"unknown template raised {exc!r}, expected UnknownTemplate")
else:
    emit("FAIL(correctness)", "an unregistered template should raise UnknownTemplate")

print(f"NOTE layout derivations for {len(DOCUMENTS)} documents "
      f"over {len(TEMPLATES)} templates: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="platen-lookup-channel-order",
    language="Python",
    mechanism="cache",
    category="printing",
    tags=["python", "layout", "cache"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
