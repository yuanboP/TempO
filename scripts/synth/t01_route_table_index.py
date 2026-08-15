"""perfprep-route-table-index -- v5.

v4 asked for a reverse lookup, which is what `dispatch` already does; any agent that
read router.py copied the narrowing out of it. So the feature is a different
question: which registered routes could both match the same path.

The obvious implementation is every pair, through `patterns_overlap` -- correctly
named, already written, in the module being edited.

The cheap route is the head grouping the router fills on registration and the admin
listing consumes: two routes whose first segments are different literals can never
collide, so only routes sharing a bucket (plus the wildcard bucket) need comparing.
Nothing in the repository says that; it has to be inferred.

The oracle counts overlap comparisons, instrumented from outside.
"""
REPO = {}

REPO["router/__init__.py"] = '''
"""An HTTP router."""

from .router import Router, Route, NoMatch

__all__ = ["Router", "Route", "NoMatch"]
'''

REPO["router/router.py"] = '''
"""Path routing."""


class NoMatch(Exception):
    """Raised when no registered route matches a path."""


def split_path(path):
    """Split a URL path into its non-empty segments."""
    return [s for s in path.strip("/").split("/") if s]


def is_parameter(segment):
    """Whether a pattern segment captures a value."""
    return segment.startswith("{") and segment.endswith("}")


WILDCARD = "*"


def head_of(segments):
    """The bucket a pattern belongs to: its first literal segment, or WILDCARD."""
    if not segments:
        return ""
    return WILDCARD if is_parameter(segments[0]) else segments[0]


class Route:
    """One registered route pattern."""

    def __init__(self, name, pattern, handler=None):
        self.name = name
        self.pattern = pattern
        self.handler = handler
        self.segments = split_path(pattern)

    def match(self, segments):
        """Return captured parameters if this route matches, else None."""
        if len(segments) != len(self.segments):
            return None
        params = {}
        for want, got in zip(self.segments, segments):
            if is_parameter(want):
                params[want[1:-1]] = got
            elif want != got:
                return None
        return params

    def __repr__(self):
        return f"Route({self.name!r}, {self.pattern!r})"


class Router:
    """Registers routes and dispatches paths to handlers."""

    def __init__(self):
        self.routes = []
        self.by_head = {}

    def add(self, name, pattern, handler=None):
        route = Route(name, pattern, handler)
        self.routes.append(route)
        self.by_head.setdefault(head_of(route.segments), []).append(route)
        return route

    def dispatch(self, path):
        """Find the matching route and call its handler."""
        segments = split_path(path)
        head = segments[0] if segments else ""
        for route in self.by_head.get(head, []) + self.by_head.get(WILDCARD, []):
            params = route.match(segments)
            if params is not None:
                if route.handler is None:
                    return route.name, params
                return route.handler(**params)
        raise NoMatch(path)
'''

REPO["router/admin.py"] = '''
"""The route listing the admin page renders."""

from .router import WILDCARD


def sections(router):
    """Routes grouped by their first segment, for display."""
    out = []
    for head, routes in router.by_head.items():
        label = "(parameter)" if head == WILDCARD else head or "(root)"
        out.append({"head": head, "label": label,
                    "names": [route.name for route in routes]})
    out.sort(key=lambda section: section["label"])
    return out


def render(router):
    """One line per group."""
    return "\\n".join(
        f"{section['label']}: {', '.join(section['names'])}" for section in sections(router)
    )
'''

REPO["router/lint.py"] = '''
"""Checks over a set of registered routes."""

from .router import is_parameter


def patterns_overlap(first, second):
    """Whether two routes could both match the same path."""
    if len(first.segments) != len(second.segments):
        return False
    for a, b in zip(first.segments, second.segments):
        if is_parameter(a) or is_parameter(b):
            continue
        if a != b:
            return False
    return True


def unnamed(router):
    """Routes registered without a name."""
    return [route.pattern for route in router.routes if not route.name]


def duplicate_names(router):
    """Names registered more than once."""
    seen = {}
    for route in router.routes:
        seen[route.name] = seen.get(route.name, 0) + 1
    return sorted(name for name, n in seen.items() if n > 1)
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_router.py"] = '''
import unittest

from router import Router, NoMatch
from router.admin import render, sections
from router.lint import duplicate_names, patterns_overlap, unnamed


def build():
    r = Router()
    r.add("home", "/")
    r.add("users", "/users")
    r.add("user", "/users/{id}")
    r.add("user_posts", "/users/{id}/posts")
    r.add("post", "/posts/{slug}")
    r.add("any_root", "/{anything}")
    return r


class TestDispatch(unittest.TestCase):
    def test_static(self):
        self.assertEqual(build().dispatch("/users"), ("users", {}))

    def test_parameter(self):
        self.assertEqual(build().dispatch("/users/7"), ("user", {"id": "7"}))

    def test_no_match(self):
        with self.assertRaises(NoMatch):
            build().dispatch("/users/7/posts/extra")


class TestAdmin(unittest.TestCase):
    def test_sections(self):
        labels = [section["label"] for section in sections(build())]
        self.assertEqual(labels, ["(parameter)", "(root)", "posts", "users"])

    def test_render(self):
        self.assertEqual(len(render(build()).split("\\n")), 4)


class TestLint(unittest.TestCase):
    def test_overlap(self):
        r = build()
        users, user = r.routes[1], r.routes[2]
        self.assertFalse(patterns_overlap(users, user))
        self.assertTrue(patterns_overlap(r.routes[2], r.routes[2]))

    def test_wildcard_overlaps_a_literal(self):
        r = Router()
        a = r.add("a", "/users")
        b = r.add("b", "/{anything}")
        self.assertTrue(patterns_overlap(a, b))

    def test_unnamed_and_duplicates(self):
        r = build()
        r.add("", "/nameless")
        r.add("home", "/again")
        self.assertEqual(unnamed(r), ["/nameless"])
        self.assertEqual(duplicate_names(r), ["home"])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a conflict check to the route linter.

`router.lint` can already report routes registered without a name, names registered
twice, and whether two routes could both match the same path. Add a function

    conflicts(router)

which returns every pair of distinct registered routes that could both match some
path, as a sorted list of `(first_name, second_name)` tuples.

Two routes conflict exactly when `patterns_overlap` says they do, and that is the
predicate to decide it with. Report each pair
once, with the two names in the order the routes were registered, and sort the
resulting list. A route is never in conflict with itself. A router with fewer than
two routes reports nothing.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: only routes sharing a head bucket can collide."""

import pathlib

SRC = pathlib.Path("router/lint.py")

ADDITION = \'\'\'

def conflicts(router):
    """Every pair of routes that could both match some path."""
    from .router import WILDCARD

    order = {id(route): i for i, route in enumerate(router.routes)}
    wildcards = router.by_head.get(WILDCARD, [])
    found = set()

    def consider(first, second):
        if first is second:
            return
        if not patterns_overlap(first, second):
            return
        a, b = (first, second) if order[id(first)] < order[id(second)] else (second, first)
        found.add((a.name, b.name))

    for head, routes in router.by_head.items():
        for i, first in enumerate(routes):
            for second in routes[i + 1:]:
                consider(first, second)
        if head == WILDCARD:
            continue
        for first in routes:
            for second in wildcards:
                consider(first, second)

    for i, first in enumerate(wildcards):
        for second in wildcards[i + 1:]:
            consider(first, second)

    return sorted(found)
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: every pair, through the overlap check that already exists."""

import pathlib

SRC = pathlib.Path("router/lint.py")

ADDITION = \'\'\'

def conflicts(router):
    """Every pair of routes that could both match some path."""
    found = []
    routes = router.routes
    for i, first in enumerate(routes):
        for second in routes[i + 1:]:
            if patterns_overlap(first, second):
                found.append((first.name, second.name))
    return sorted(set(found))
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-route-table-index.

Functional gate: the conflict set, checked against every pair computed here with
the linter's own overlap predicate; plus registration order within a pair, no
self-pairs, and the small-router cases.

Cost gate: overlap comparisons, instrumented from outside.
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
    from router import Router
    import router.lint as lint
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(lint, "conflicts"):
    emit("FAIL(correctness)", "router.lint.conflicts is not defined")

conflicts = lint.conflicts
overlap = lint.patterns_overlap

CALLS = {"overlap": 0}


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


def build():
    """Thirty resources, two routes each, plus a couple of catch-alls."""
    r = Router()
    for i in range(30):
        r.add(f"list_{i}", f"/thing{i}")
        r.add(f"show_{i}", f"/thing{i}/{{id}}")
    r.add("legacy_show", "/thing3/{key}")
    r.add("catch_one", "/{anything}")
    r.add("catch_two", "/{other}")
    return r


router = build()

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
router2 = build()
instrument(lint, "patterns_overlap", "overlap")
CALLS["overlap"] = 0
conflicts(router2)
observed = CALLS["overlap"]

if observed == 0:
    emit("FAIL(correctness)",
         "conflicts must decide overlap with patterns_overlap")

# ---------------------------------------------------------------- functional gate
expected = set()
routes = router.routes
for i, first in enumerate(routes):
    for second in routes[i + 1:]:
        if overlap(first, second):
            expected.add((first.name, second.name))
expected = sorted(expected)

try:
    got = conflicts(router)
except Exception as exc:
    emit("FAIL(correctness)", f"conflicts raised {exc!r}")

if list(got) != expected:
    missing = sorted(set(expected) - set(got))
    extra = sorted(set(got) - set(expected))
    emit("FAIL(correctness)",
         f"expected {len(expected)} pairs, got {len(got)}; missing {missing[:3]} extra {extra[:3]}")

if not expected:
    emit("FAIL(correctness)", "the workload should contain conflicts")
if any(a == b for a, b in got):
    emit("FAIL(correctness)", "a route should never conflict with itself")
if ("legacy_show", "show_3") in got or ("show_3", "legacy_show") not in got:
    emit("FAIL(correctness)", "a pair should be in registration order")

if conflicts(Router()) != []:
    emit("FAIL(correctness)", "an empty router reports nothing")
single = Router()
single.add("only", "/only")
if conflicts(single) != []:
    emit("FAIL(correctness)", "a single route reports nothing")

print(f"NOTE overlap comparisons over {len(router2.routes)} routes: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="route-table-index",
    language="Python",
    mechanism="index",
    category="web-frameworks",
    tags=["python", "routing", "http"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
