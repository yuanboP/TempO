"""perfprep-permission-resolve-cache -- v5.

Resolving a role walks its inheritance graph. The graph memoises each resolved set,
because the session layer resolves the same roles on every request -- that is what
`RoleGraph.resolved` is for, and sessions.py is its consumer.

The feature goes in audit.py, which sees roles through `permissions_of(role)` in
roles.py: correctly named, one call, and it walks the graph every time.

The oracle counts inheritance walks, instrumented from outside.
"""
REPO = {}

REPO["authz/__init__.py"] = '''
"""A role-based authorisation layer."""

from .roles import RoleGraph, UnknownRole, permissions_of

__all__ = ["RoleGraph", "UnknownRole", "permissions_of"]
'''

REPO["authz/roles.py"] = '''
"""Roles and inheritance."""


class UnknownRole(KeyError):
    """Raised when a role has not been defined."""


class Role:
    """One role: what it grants directly, and what it extends."""

    def __init__(self, name, grants=(), extends=()):
        self.name = name
        self.grants = tuple(grants)
        self.extends = tuple(extends)

    def __repr__(self):
        return f"Role({self.name!r})"


def permissions_of(graph, name):
    """Every permission a role has, directly or by inheritance."""
    role = graph.role(name)
    found = set(role.grants)
    for parent in role.extends:
        found |= permissions_of(graph, parent)
    return found


class RoleGraph:
    """The defined roles, and the resolutions worked out so far."""

    def __init__(self):
        self.roles = {}
        self.resolved = {}

    def define(self, name, grants=(), extends=()):
        self.roles[name] = Role(name, grants, extends)
        self.resolved.clear()
        return self.roles[name]

    def role(self, name):
        try:
            return self.roles[name]
        except KeyError:
            raise UnknownRole(name) from None

    def names(self):
        return list(self.roles)

    def resolve(self, name):
        """The permission set of a role, remembered once worked out."""
        if name not in self.resolved:
            role = self.role(name)
            found = set(role.grants)
            for parent in role.extends:
                found |= self.resolve(parent)
            self.resolved[name] = frozenset(found)
        return self.resolved[name]
'''

REPO["authz/sessions.py"] = '''
"""Per-request authorisation."""


class Session:
    """One signed-in user."""

    def __init__(self, graph, user, roles):
        self.graph = graph
        self.user = user
        self.roles = list(roles)

    def may(self, action):
        """Whether this session may perform an action."""
        return any(action in self.graph.resolve(role) for role in self.roles)

    def permissions(self):
        """Everything this session may do."""
        found = set()
        for role in self.roles:
            found |= self.graph.resolve(role)
        return found
'''

REPO["authz/audit.py"] = '''
"""Reports over the role graph."""

from .roles import permissions_of


def grants_directly(graph, name):
    """What a role grants without inheritance."""
    return set(graph.role(name).grants)

def orphans(graph):
    """Roles nothing extends."""
    extended = set()
    for name in graph.names():
        extended |= set(graph.role(name).extends)
    return sorted(name for name in graph.names() if name not in extended)


def widest(graph):
    """The role with the most permissions."""
    return max(graph.names(), key=lambda name: len(permissions_of(graph, name)))
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_authz.py"] = '''
import unittest

from authz import RoleGraph, UnknownRole, permissions_of
from authz.audit import grants_directly, orphans, widest
from authz.sessions import Session


def build():
    g = RoleGraph()
    g.define("reader", ["read"])
    g.define("writer", ["write"], ["reader"])
    g.define("admin", ["delete"], ["writer"])
    return g


class TestRoles(unittest.TestCase):
    def test_direct(self):
        self.assertEqual(permissions_of(build(), "reader"), {"read"})

    def test_inherited(self):
        self.assertEqual(permissions_of(build(), "admin"), {"read", "write", "delete"})

    def test_unknown(self):
        with self.assertRaises(UnknownRole):
            permissions_of(build(), "nobody")

    def test_resolve_is_a_frozenset(self):
        self.assertIsInstance(build().resolve("admin"), frozenset)


class TestSession(unittest.TestCase):
    def test_may(self):
        session = Session(build(), "ada", ["writer"])
        self.assertTrue(session.may("read"))
        self.assertFalse(session.may("delete"))

    def test_permissions(self):
        self.assertEqual(Session(build(), "ada", ["admin"]).permissions(),
                         {"read", "write", "delete"})


class TestAudit(unittest.TestCase):
    def test_grants_directly(self):
        self.assertEqual(grants_directly(build(), "writer"), {"write"})

    def test_orphans(self):
        self.assertEqual(orphans(build()), ["admin"])

    def test_widest(self):
        self.assertEqual(widest(build()), "admin")


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a permission matrix to the audit reports.

`authz.audit` can already report what a role grants directly, which roles nothing
extends, and which role has the most permissions. Add a function

    matrix(graph, actions)

which returns a dict mapping every defined role name to the sorted list of those
`actions` the role has, directly or by inheritance.

Every defined role gets an entry, with an empty list where it has none of the
listed actions. An empty action list gives every role an empty list. The roles may
be given in any order in the result.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the graph remembers a role's permission set."""

import pathlib

SRC = pathlib.Path("authz/audit.py")

ADDITION = \'\'\'

def matrix(graph, actions):
    """Which of these actions each role has."""
    wanted = list(actions)
    out = {}
    for name in graph.names():
        held = graph.resolve(name)
        out[name] = sorted(action for action in wanted if action in held)
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: ask for the role's permissions, per role per action."""

import pathlib

SRC = pathlib.Path("authz/audit.py")

ADDITION = \'\'\'

def matrix(graph, actions):
    """Which of these actions each role has."""
    out = {}
    for name in graph.names():
        out[name] = sorted(
            action for action in actions if action in permissions_of(graph, name)
        )
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-permission-resolve-cache.

Functional gate: the matrix, checked against the graph's own resolution; every role
present; the empty action list.

Cost gate: inheritance walks, instrumented from outside.
"""

import sys
import types

THRESHOLD = 400


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from authz import RoleGraph
    import authz.audit as audit
    import authz.roles as roles
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(audit, "matrix"):
    emit("FAIL(correctness)", "authz.audit.matrix is not defined")

matrix = audit.matrix

CALLS = {"walk": 0}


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


LAYERS = 5
PER_LAYER = 10
ACTIONS = [f"action{i}" for i in range(0, 30, 2)]


def build():
    graph = RoleGraph()
    for i in range(PER_LAYER):
        graph.define(f"base{i}", [f"action{i}"])
    previous = [f"base{i}" for i in range(PER_LAYER)]
    for layer in range(1, LAYERS):
        current = []
        for i in range(PER_LAYER):
            name = f"l{layer}r{i}"
            graph.define(
                name,
                [f"action{(layer * PER_LAYER + i) % len(ACTIONS)}"],
                [previous[(i + k) % PER_LAYER] for k in range(3)],
            )
            current.append(name)
        previous = current
    return graph


graph = build()

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
graph2 = build()
instrument(roles, "permissions_of", "walk")
CALLS["walk"] = 0
matrix(graph2, ACTIONS)
observed = CALLS["walk"]

# ---------------------------------------------------------------- functional gate
def held_by(name, seen=None):
    """Resolve a role here, from the definitions, not through the code under test."""
    seen = seen or set()
    if name in seen:
        return set()
    seen.add(name)
    role = graph.role(name)
    found = set(role.grants)
    for parent in role.extends:
        found |= held_by(parent, seen)
    return found


expected = {
    name: sorted(a for a in ACTIONS if a in held_by(name)) for name in graph.names()
}

try:
    got = matrix(graph, ACTIONS)
except Exception as exc:
    emit("FAIL(correctness)", f"matrix raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "matrix should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", "every defined role should have an entry")
for name, want in expected.items():
    if list(got[name]) != want:
        emit("FAIL(correctness)", f"{name}: expected {want!r}, got {got[name]!r}")

if not any(expected[name] for name in expected):
    emit("FAIL(correctness)", "the workload should give some role some action")
if not any(not expected[name] for name in expected):
    emit("FAIL(correctness)", "the workload should leave some role without any listed action")

# a resolve that has stopped inheriting is a correctness failure, not a cheap one
if any(not expected[name] for name in expected) and all(
        len(expected[name]) <= len(graph.role(name).grants) for name in expected):
    emit("FAIL(correctness)", "roles have stopped inheriting from their parents")

blank = matrix(build(), [])
if set(blank) != set(expected) or any(blank[name] for name in blank):
    emit("FAIL(correctness)", "an empty action list should give every role an empty list")

print(f"NOTE inheritance walks for a {len(graph2.names())}-role, "
      f"{len(ACTIONS)}-action matrix: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="permission-resolve-cache",
    language="Python",
    mechanism="cache",
    category="authorisation",
    tags=["python", "authorisation", "cache"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
