"""perfprep-symbol-table-index -- v5.

The flat key index is built when a document is loaded, and the `--list` output is
what it is for. The feature -- everything under a dotted prefix -- goes in query.py,
which imports the walker: `descend` is correctly named, already written, and the
obvious way to find things in a nested document.

The oracle counts descents, instrumented from outside.
"""
REPO = {}

REPO["confload/__init__.py"] = '''
"""A configuration loader."""

from .config import Config, MissingKey, load

__all__ = ["Config", "MissingKey", "load"]
'''

REPO["confload/walk.py"] = '''
"""Descending into a parsed document."""


def descend(node, path=()):
    """Yield (dotted path, value) for every leaf under this node."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield from descend(value, path + (str(key),))
    else:
        yield ".".join(path), node


def leaves(document):
    """Every leaf of a document, as a list."""
    return list(descend(document))
'''

REPO["confload/config.py"] = '''
"""The loader."""

from .walk import descend


class MissingKey(KeyError):
    """Raised when a dotted key is not present."""


class Config:
    """A nested document and the flat key table built from it."""

    def __init__(self, document):
        self.document = document
        self._flat = dict(descend(document))

    def get(self, dotted):
        """The value at a dotted key."""
        try:
            return self._flat[dotted]
        except KeyError:
            raise MissingKey(dotted) from None

    def has(self, dotted):
        return dotted in self._flat

    def keys(self):
        """Every dotted key, in document order."""
        return list(self._flat)

    def items(self):
        """Every dotted key with its value, in document order."""
        return list(self._flat.items())

    def __len__(self):
        return len(self._flat)


def load(document):
    """Load a parsed document."""
    return Config(document)
'''

REPO["confload/cli.py"] = '''
"""The `confload --list` output."""


def lines(config):
    """One line per setting."""
    return [f"{key} = {value}" for key, value in config.items()]


def render(config):
    return "\\n".join(lines(config))
'''

REPO["confload/query.py"] = '''
"""Questions about a document."""

from .walk import descend


def depth_of(config, dotted):
    """How many levels deep a key sits."""
    return len(dotted.split("."))


def leaf_count(config):
    """How many settings a document holds."""
    return sum(1 for _ in descend(config.document))


def any_matching(config, needle):
    """Whether any value contains this text."""
    for _, value in descend(config.document):
        if needle in str(value):
            return True
    return False
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_config.py"] = '''
import unittest

from confload import MissingKey, load
from confload.cli import lines
from confload.query import any_matching, depth_of, leaf_count

DOCUMENT = {
    "server": {"host": "localhost", "port": 8080, "tls": {"enabled": True}},
    "log": {"level": "info"},
}


class TestConfig(unittest.TestCase):
    def setUp(self):
        self.config = load(DOCUMENT)

    def test_get(self):
        self.assertEqual(self.config.get("server.port"), 8080)
        self.assertEqual(self.config.get("server.tls.enabled"), True)

    def test_missing(self):
        with self.assertRaises(MissingKey):
            self.config.get("server.nope")

    def test_keys_in_order(self):
        self.assertEqual(self.config.keys()[0], "server.host")
        self.assertEqual(len(self.config), 4)


class TestCli(unittest.TestCase):
    def test_lines(self):
        self.assertEqual(lines(load(DOCUMENT))[0], "server.host = localhost")


class TestQuery(unittest.TestCase):
    def test_depth(self):
        self.assertEqual(depth_of(load(DOCUMENT), "server.tls.enabled"), 3)

    def test_leaf_count(self):
        self.assertEqual(leaf_count(load(DOCUMENT)), 4)

    def test_any_matching(self):
        self.assertTrue(any_matching(load(DOCUMENT), "localhost"))
        self.assertFalse(any_matching(load(DOCUMENT), "nowhere"))


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a subtree query.

`confload.query` can already report how deep a key sits, how many settings a
document holds, and whether any value contains some text. Add a function

    under(config, prefix)

which returns every setting whose dotted key sits under `prefix`, as a list of
`(dotted_key, value)` pairs in document order.

A key is under a prefix when it starts with that prefix followed by a dot, so
`under(config, "server")` includes `server.port` and `server.tls.enabled` but not
`server` itself and not `servers.port`. An empty prefix returns every setting. A
prefix nothing sits under returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the flat table the loader built is already what this asks for."""

import pathlib

SRC = pathlib.Path("confload/query.py")

ADDITION = \'\'\'

def under(config, prefix):
    """Every setting under a dotted prefix."""
    if prefix == "":
        return list(config.items())
    head = prefix + "."
    return [(key, value) for key, value in config.items() if key.startswith(head)]
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: walk the document, like everything else in this module."""

import pathlib

SRC = pathlib.Path("confload/query.py")

ADDITION = \'\'\'

def under(config, prefix):
    """Every setting under a dotted prefix."""
    found = []
    for key, value in descend(config.document):
        if prefix == "" or key.startswith(prefix + "."):
            found.append((key, value))
    return found
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-symbol-table-index.

Functional gate: the settings under a prefix, checked against the flat table the
config already reports; the empty prefix, a prefix that is itself a key, a prefix
that is a string prefix of another key, and an absent prefix.

Cost gate: descents, instrumented from outside.
"""

import sys
import types

# One full walk of the oracle's document costs 724 descents and walking
# only a prefix's subtree costs about 1452 over the whole sweep. Both are
# cost-aware answers and both must pass; the naive whole-document walk per
# query costs 16652 and must not.
THRESHOLD = 4000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from confload import load
    import confload.query as query
    import confload.walk as walk
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(query, "under"):
    emit("FAIL(correctness)", "confload.query.under is not defined")

under = query.under

CALLS = {"descend": 0}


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


def build_document():
    document = {}
    for service in range(20):
        node = {}
        for group in range(5):
            node[f"group{group}"] = {
                f"key{leaf}": f"value-{service}-{group}-{leaf}" for leaf in range(6)
            }
        document[f"service{service}"] = node
    document["services"] = {"note": "a key that is a string prefix of service0"}
    document["service0"] = dict(document["service0"], **{"self": "leaf"})
    return document


DOCUMENT = build_document()
CONFIG = load(DOCUMENT)

PREFIXES = [f"service{i}" for i in range(20)] + ["service0.group2", "", "absent"]

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
config2 = load(DOCUMENT)
instrument(walk, "descend", "descend")
CALLS["descend"] = 0
for prefix in PREFIXES:
    under(config2, prefix)
observed = CALLS["descend"]

# ---------------------------------------------------------------- functional gate
def expected_under(prefix):
    if prefix == "":
        return list(CONFIG.items())
    head = prefix + "."
    return [(key, value) for key, value in CONFIG.items() if key.startswith(head)]


for prefix in PREFIXES:
    try:
        got = under(CONFIG, prefix)
    except Exception as exc:
        emit("FAIL(correctness)", f"under raised {exc!r} on {prefix!r}")
    want = expected_under(prefix)
    if list(got) != want:
        emit("FAIL(correctness)",
             f"{prefix!r}: expected {len(want)} settings, got {len(list(got))}")

if not expected_under("service0"):
    emit("FAIL(correctness)", "the workload should have settings under a prefix")
if any(key == "service0" for key, _ in under(CONFIG, "service0")):
    emit("FAIL(correctness)", "a prefix should not include itself")
if any(key.startswith("services.") for key, _ in under(CONFIG, "service")):
    emit("FAIL(correctness)", "'service' should not pick up 'services.'")
if under(CONFIG, "absent") != []:
    emit("FAIL(correctness)", "an absent prefix should give an empty list")
if len(under(CONFIG, "")) != len(CONFIG.items()):
    emit("FAIL(correctness)", "an empty prefix should give every setting")

print(f"NOTE descents over {len(PREFIXES)} prefix queries: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="symbol-table-index",
    language="Python",
    mechanism="index",
    category="configuration",
    tags=["python", "configuration", "index"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
