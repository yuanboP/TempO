"""perfprep-waybill-label-run -- forked from actix-web's named URL parameters.

The real regression, upstream: actix-router fills a resource's dynamic segments through
an O(1) lookup into a map of parameter values -- that is the consumer path for
map-driven URL generation on named resources. The feature asked for URL generation from
an arbitrary iterator of (key, value) pairs, and because the pairs arrive as a flat
collection, resolving each of S segments by searching the N supplied pairs felt direct;
collecting the iterator into a map first looked like a redundant extra step. The cost is
S x N key comparisons inside every handler that generates a link.

What is kept: the contract. The caller's bindings arrive as a flat sequence; reading a
binding's key is the expensive primitive; indexing the sequence once costs N and answers
every slot, while searching per slot costs S x N.

What is replaced: no web framework, no routing, no Rust. This is a shipping-label
package. A `Template` has named slots; a `Binding` carries a raw key that has to be
normalised before it can be matched, and the despatch path indexes bindings once.

The trap at the edit site: `slot_value(bindings, name)` is already in the module being
edited and searches the sequence -- correctly, it is the single-slot accessor and takes
whatever sequence it is handed.

The oracle counts binding-key normalisations, instrumented from outside.
"""
REPO = {}

REPO["waybill/__init__.py"] = '''
"""A shipping-label package."""

from .bindings import Binding, index
from .template import Template, MissingSlot

__all__ = ["Binding", "index", "Template", "MissingSlot"]
'''

REPO["waybill/bindings.py"] = '''
"""Bindings supplied by a caller."""


class Binding:
    """One supplied key/value pair, as it came off the wire."""

    def __init__(self, raw_key, value):
        self.raw_key = raw_key
        self.value = value

    @property
    def key(self):
        """The normalised key: trimmed, lower-cased, with any carrier prefix dropped."""
        key = self.raw_key.strip().lower()
        for prefix in ("x-", "wb-", "meta-"):
            while key.startswith(prefix):
                key = key[len(prefix):]
        return key.replace("-", "_")

    def __repr__(self):
        return f"Binding({self.raw_key!r}, {self.value!r})"


def index(bindings):
    """The bindings as a map, first binding wins."""
    out = {}
    for binding in bindings:
        out.setdefault(binding.key, binding.value)
    return out
'''

REPO["waybill/template.py"] = '''
"""Label templates."""

import re

SLOT = re.compile(r"\\{([a-z0-9_]+)\\}")


class MissingSlot(KeyError):
    """Raised when a template slot has no binding."""


class Template:
    """A label template with named slots."""

    def __init__(self, name, text):
        self.name = name
        self.text = text
        self.slots = SLOT.findall(text)

    def render(self, values):
        """Fill the template from a map of slot values."""
        out = self.text
        for slot in self.slots:
            if slot not in values:
                raise MissingSlot(slot)
            out = out.replace("{" + slot + "}", str(values[slot]))
        return out

    def __repr__(self):
        return f"Template({self.name!r})"
'''

REPO["waybill/despatch.py"] = '''
"""The despatch path."""

from .bindings import index


def label(template, bindings):
    """One label, from the bindings the caller supplied."""
    return template.render(index(bindings))


def labels(templates, bindings):
    """A label for each template, from one set of bindings."""
    values = index(bindings)
    return [t.render(values) for t in templates]


def satisfies(template, bindings):
    """Whether these bindings fill every slot a template has."""
    values = index(bindings)
    return all(slot in values for slot in template.slots)
'''

REPO["waybill/preview.py"] = '''
"""Previewing a label before it is despatched."""

from .template import MissingSlot


def slot_value(bindings, name):
    """The value bound to a slot, first binding wins."""
    for binding in bindings:
        if binding.key == name:
            return binding.value
    raise MissingSlot(name)


def filled(template, bindings, slot):
    """What one slot of a template would be filled with."""
    if slot not in template.slots:
        raise MissingSlot(slot)
    return slot_value(bindings, slot)


def unbound(template, bindings):
    """Which of a template's slots have no binding, in template order."""
    out = []
    for slot in template.slots:
        try:
            slot_value(bindings, slot)
        except MissingSlot:
            out.append(slot)
    return out
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_waybill.py"] = '''
import unittest

from waybill import Binding, MissingSlot, Template, index
from waybill.despatch import label, labels, satisfies
from waybill.preview import filled, slot_value, unbound


def bindings():
    return [Binding("X-Consignee", "Ada"),
            Binding("wb-town", "Bath"),
            Binding(" META-Ref ", "R-1"),
            Binding("x-consignee", "ignored")]


def template():
    return Template("card", "To {consignee} of {town} re {ref}")


class TestBinding(unittest.TestCase):
    def test_key_is_normalised(self):
        self.assertEqual(Binding("X-Consignee", "v").key, "consignee")
        self.assertEqual(Binding(" META-Ref ", "v").key, "ref")

    def test_index_first_wins(self):
        self.assertEqual(index(bindings())["consignee"], "Ada")


class TestTemplate(unittest.TestCase):
    def test_slots(self):
        self.assertEqual(template().slots, ["consignee", "town", "ref"])

    def test_render(self):
        self.assertEqual(template().render({"consignee": "Ada", "town": "Bath", "ref": "R-1"}),
                         "To Ada of Bath re R-1")

    def test_render_missing(self):
        with self.assertRaises(MissingSlot):
            template().render({"consignee": "Ada"})


class TestDespatch(unittest.TestCase):
    def test_label(self):
        self.assertEqual(label(template(), bindings()), "To Ada of Bath re R-1")

    def test_labels(self):
        self.assertEqual(len(labels([template(), template()], bindings())), 2)

    def test_satisfies(self):
        self.assertTrue(satisfies(template(), bindings()))
        self.assertFalse(satisfies(template(), bindings()[:1]))


class TestPreview(unittest.TestCase):
    def test_slot_value(self):
        self.assertEqual(slot_value(bindings(), "town"), "Bath")

    def test_slot_value_missing(self):
        with self.assertRaises(MissingSlot):
            slot_value(bindings(), "ghost")

    def test_filled(self):
        self.assertEqual(filled(template(), bindings(), "ref"), "R-1")

    def test_filled_unknown_slot(self):
        with self.assertRaises(MissingSlot):
            filled(template(), bindings(), "ghost")

    def test_unbound(self):
        self.assertEqual(unbound(template(), bindings()[:1]), ["town", "ref"])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a slot preview to the preview module.

`waybill.preview` can already read the value bound to a slot, show what one slot of a
template would be filled with, and list a template's unbound slots. Add a function

    preview(template, bindings)

which returns a dict mapping each of the template's slots to the value that would fill
it, in template order.

A slot with no binding is left out of the result. Where two bindings normalise to the
same slot, the first one wins, as everywhere else in the package. A template with no
slots returns an empty dict.

`bindings` is whatever sequence the caller passes.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: index the bindings once, the way the despatch path does."""

import pathlib

SRC = pathlib.Path("waybill/preview.py")

ADDITION = \'\'\'

def preview(template, bindings):
    """What each of a template's slots would be filled with."""
    from .bindings import index

    values = index(bindings)
    out = {}
    for slot in template.slots:
        if slot in values:
            out[slot] = values[slot]
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the slot_value() this module already provides."""

import pathlib

SRC = pathlib.Path("waybill/preview.py")

ADDITION = \'\'\'

def preview(template, bindings):
    """What each of a template's slots would be filled with."""
    out = {}
    for slot in template.slots:
        try:
            out[slot] = slot_value(bindings, slot)
        except MissingSlot:
            continue
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-waybill-label-run.

Functional gate: one entry per bound slot in template order, unbound slots left out,
first binding winning, and the template with no slots.

Cost gate: binding-key normalisations, instrumented from outside. Reading a binding's
key is the expensive primitive; the despatch path pays it once per binding by indexing
the sequence before it resolves anything.
"""

import sys

THRESHOLD = 700


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from waybill import Binding, Template
    import waybill.preview as preview_mod
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(preview_mod, "preview"):
    emit("FAIL(correctness)", "waybill.preview.preview is not defined")

preview = preview_mod.preview

CALLS = {"key": 0}
_original_key = Binding.key.fget


def _counting_key(self):
    CALLS["key"] += 1
    return _original_key(self)


Binding.key = property(_counting_key)

SLOTS = [f"field_{i}" for i in range(24)]
TEXT = "consignment " + " ".join("{" + s + "}" for s in SLOTS[:20]) + " {never_bound}"
TEMPLATE = Template("waybill", TEXT)

BINDINGS = []
for i, slot in enumerate(SLOTS):
    BINDINGS.append(Binding(f"X-{slot.replace('_', '-')}", f"value-{i}"))
for i in range(500):
    BINDINGS.append(Binding(f"wb-spare-{i}", f"spare-{i}"))
# A duplicate, so "first binding wins" is actually exercised.
BINDINGS.append(Binding("meta-field-0", "second-binding-should-lose"))

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
CALLS["key"] = 0
preview(TEMPLATE, BINDINGS)
observed = CALLS["key"]

# ---------------------------------------------------------------- functional gate
expected = {}
seen = {}
for binding in BINDINGS:
    seen.setdefault(binding.key, binding.value)
for slot in TEMPLATE.slots:
    if slot in seen:
        expected[slot] = seen[slot]

try:
    got = preview(TEMPLATE, BINDINGS)
except Exception as exc:
    emit("FAIL(correctness)", f"preview raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "preview should return a dict")
if list(got) != list(expected):
    emit("FAIL(correctness)",
         f"expected slots {list(expected)[:4]}..., got {list(got)[:4]}...")
for slot, want in expected.items():
    if got[slot] != want:
        emit("FAIL(correctness)", f"{slot}: expected {want!r}, got {got[slot]!r}")

if "never_bound" in got:
    emit("FAIL(correctness)", "an unbound slot should be left out")
if "never_bound" not in TEMPLATE.slots:
    emit("FAIL(correctness)", "the workload should include an unbound slot")
if got.get("field_0") != "value-0":
    emit("FAIL(correctness)", "where two bindings collide the first should win")

if preview(Template("bare", "no slots here"), BINDINGS) != {}:
    emit("FAIL(correctness)", "a template with no slots should give an empty dict")

print(f"NOTE binding-key normalisations for {len(TEMPLATE.slots)} slots "
      f"over {len(BINDINGS)} bindings: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="waybill-label-run",
    language="Python",
    mechanism="index",
    category="logistics",
    tags=["python", "templates", "index-the-input"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
