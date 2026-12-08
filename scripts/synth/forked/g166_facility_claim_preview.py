"""Benchmark task: zonecast, previewing which declarations claim an address.

Forked from a router shaped regression: a matcher is settled once, when a rule
is registered, and every consumer reuses it. A feature that rebuilds the matcher
per input pays that build again for every address it looks at.
"""

SPEC = dict(
    slug="facility-claim-preview",
    language="Python",
    mechanism="cache",
    category="facility",
    tags=[
        "pattern-matching",
        "registry",
        "dispatch",
        "site-addressing",
        "compiled-matcher",
        "python",
    ],
    instruction='''\
## Preview which declarations claim a batch of addresses

When a site is commissioned the field team hands us a list of zone addresses and
asks, for each one, which declarations in the sheet claim it. `report.trace`
answers that for a single address and reports only the declaration the registry
settles on, so an operator cannot see the ones sitting behind it.

Add `preview_claims(registry, addresses, only=None)` to `zonecast/report.py`.

### Result shape

Return a list with one entry per address, an entry being:

```python
{"address": "north/riser-3/valve/07",
 "claims": [
     {"handler": "north_riser_valves", "channel": "control",
      "params": {"point": "07"}},
     {"handler": "valves", "channel": "control",
      "params": {"riser": "riser-3", "point": "07"}},
 ]}
```

### Behaviour

- Entries come back in the same order as `addresses`, and an address that
  appears twice in the input gets two entries.
- `claims` holds every declaration that claims the address, not just the one
  `Registry.resolve` would settle on.
- Claims are listed in the order the sheet declares them, the order
  `handler_table` uses -- not in resolution order.
- `params` is what that declaration's pattern read out of the address, and is
  `{}` for a pattern that names no parameters.
- An address that no declaration claims still gets an entry, with `claims` set
  to `[]`.
- `only`, when given, is a zone-address pattern. Addresses it does not claim are
  left out of the result altogether -- no entry at all, not an empty one. When
  `only` is `None` every address gets an entry.
- `address` is echoed back exactly as it was given.

The package's existing tests must keep passing.
''',
    repo_files={
        'README.md': '''\
# zonecast

Name the points on a site, decide who owns them.

A **zone address** is a slash separated path naming one physical point:

```
north/riser-3/valve/07
```

A **rule sheet** declares which handler owns which addresses:

```python
from zonecast import load_sheet, Dispatcher

registry = load_sheet({
    "rules": [
        {"pattern": "north/riser-3/valve/:point",
         "handler": "north_riser_valves", "channel": "control"},
        {"pattern": "north/:riser/valve/:point",
         "handler": "valves", "channel": "control"},
        {"pattern": "roof/:unit/**",
         "handler": "roof_units", "channel": "telemetry"},
    ]
})

dispatcher = Dispatcher(registry, handlers)
dispatcher.send("north/riser-3/valve/07", {"position": 0.4})
```

## Pattern segments

| segment  | claims                              | captures       |
| -------- | ----------------------------------- | -------------- |
| `valve`  | exactly that segment                | nothing        |
| `:point` | one segment                         | under `point`  |
| `*`      | one segment                         | nothing        |
| `**`     | every remaining segment; closes the pattern | nothing |

## Resolution

A registry settles its rules into bindings as they are registered and keeps
them in resolution order: patterns made of heavier segments are tried first
(a literal outweighs `:name`, which outweighs `*`, which outweighs `**`), and
registration order breaks ties. `Registry.resolve` walks that order and hands
back the first binding that claims the address, together with the parameters
the pattern read out of it.

## Modules

| module        | holds                                                     |
| ------------- | --------------------------------------------------------- |
| `pattern.py`  | the pattern grammar and the matchers it produces           |
| `bindings.py` | `Rule`, `Binding`, and the `Registry` that resolves        |
| `loader.py`   | reading a rule sheet, and checking it against its examples |
| `dispatch.py` | handing payloads to the handler an address names           |
| `report.py`   | read only views for operators looking at a site            |

## Tests

```
python3 -m unittest discover -s tests -t .
```
''',
        'zonecast/__init__.py': '''\
"""zonecast -- name the points on a site and decide who owns them."""

from .bindings import Binding, DuplicateRule, Registry, Resolution, Rule
from .dispatch import Dispatcher, MissingHandler, Unrouted
from .loader import SheetError, load_sheet
from .pattern import CompiledPattern, PatternError, capture, compile_pattern

__all__ = [
    "Binding",
    "CompiledPattern",
    "Dispatcher",
    "DuplicateRule",
    "MissingHandler",
    "PatternError",
    "Registry",
    "Resolution",
    "Rule",
    "SheetError",
    "Unrouted",
    "capture",
    "compile_pattern",
    "load_sheet",
]

__version__ = "0.6.2"
''',
        'zonecast/pattern.py': '''\
"""Zone-address patterns.

A zone address is a slash separated path naming a physical point on a site::

    north/riser-3/valve/07

A pattern is the same shape with three extra segment kinds:

``:name``  claims one segment and captures it under ``name``
``*``      claims one segment and captures nothing
``**``     closes the pattern and claims every remaining segment
"""

import re

_TOKEN = re.compile(r"^[A-Za-z0-9_.-]+$")


class PatternError(ValueError):
    """Raised when a pattern is not well formed."""


class CompiledPattern(object):
    """A pattern that has been turned into a matcher."""

    __slots__ = ("text", "params", "weight", "_regex")

    def __init__(self, text, regex, params, weight):
        self.text = text
        self.params = params
        self.weight = weight
        self._regex = regex

    def match(self, address):
        """Return the captured parameters, or ``None`` when nothing is claimed."""
        found = self._regex.match("/" + str(address).strip("/"))
        if found is None:
            return None
        return dict(found.groupdict())

    def claims(self, address):
        return self.match(address) is not None

    def __repr__(self):
        return "CompiledPattern(%r)" % (self.text,)


def segments(text):
    """Split a pattern or an address into its segments."""
    stripped = str(text).strip("/")
    if not stripped:
        return []
    return stripped.split("/")


def compile_pattern(text):
    """Turn ``text`` into a :class:`CompiledPattern`."""
    if not isinstance(text, str) or not text.strip("/ "):
        raise PatternError("a pattern needs at least one segment: %r" % (text,))
    parts = []
    params = []
    weight = 0
    pieces = segments(text)
    for index, seg in enumerate(pieces):
        if seg == "**":
            if index != len(pieces) - 1:
                raise PatternError("'**' may only close a pattern: %r" % (text,))
            parts.append(r"(?:/[^/]+)*")
        elif seg == "*":
            parts.append(r"/[^/]+")
            weight += 1
        elif seg.startswith(":"):
            name = seg[1:]
            if not _TOKEN.match(name):
                raise PatternError("bad parameter name %r in %r" % (name, text))
            if name in params:
                raise PatternError("duplicate parameter %r in %r" % (name, text))
            params.append(name)
            parts.append(r"/(?P<%s>[^/]+)" % name)
            weight += 2
        else:
            if not _TOKEN.match(seg):
                raise PatternError("bad segment %r in %r" % (seg, text))
            parts.append("/" + re.escape(seg))
            weight += 3
    return CompiledPattern(text, re.compile("^" + "".join(parts) + "$"), tuple(params), weight)


def capture(text, address):
    """Read the parameters ``text`` finds in ``address``, or ``None``."""
    return compile_pattern(text).match(address)


def is_pattern(text):
    """Say whether ``text`` is a well formed pattern."""
    try:
        compile_pattern(text)
    except PatternError:
        return False
    return True
''',
        'zonecast/bindings.py': '''\
"""Rules, their bindings, and the registry that resolves addresses."""

from . import pattern


class Rule(object):
    """A declaration: this pattern belongs to this handler on this channel."""

    __slots__ = ("pattern", "handler", "channel", "note", "example")

    def __init__(self, pattern, handler, channel="default", note="", example=None):
        self.pattern = pattern
        self.handler = handler
        self.channel = channel
        self.note = note
        self.example = example

    def __eq__(self, other):
        if not isinstance(other, Rule):
            return NotImplemented
        return (
            self.pattern == other.pattern
            and self.handler == other.handler
            and self.channel == other.channel
        )

    def __hash__(self):
        return hash((self.pattern, self.handler, self.channel))

    def __repr__(self):
        return "Rule(%r, %r, channel=%r)" % (self.pattern, self.handler, self.channel)


class Binding(object):
    """A rule paired with the matcher its pattern produced."""

    __slots__ = ("rule", "matcher", "order")

    def __init__(self, rule, order):
        self.rule = rule
        self.matcher = pattern.compile_pattern(rule.pattern)
        self.order = order

    @property
    def handler(self):
        return self.rule.handler

    @property
    def channel(self):
        return self.rule.channel

    @property
    def weight(self):
        return self.matcher.weight

    def __repr__(self):
        return "Binding(%r -> %s)" % (self.rule.pattern, self.rule.handler)


class Resolution(object):
    """What the registry decided about one address."""

    __slots__ = ("binding", "params")

    def __init__(self, binding, params):
        self.binding = binding
        self.params = params

    @property
    def handler(self):
        return self.binding.handler

    @property
    def channel(self):
        return self.binding.channel

    def __repr__(self):
        return "Resolution(%s, %r)" % (self.binding.handler, self.params)


class DuplicateRule(ValueError):
    """Raised when the same pattern is registered twice on one channel."""


class Registry(object):
    """Holds the rules of a site and answers address questions about them.

    Bindings are settled as rules arrive and kept in resolution order:
    heavier patterns first, and registration order breaking ties.
    """

    def __init__(self):
        self._rules = []
        self._bindings = []

    def register(self, rule):
        """Take one :class:`Rule` into the registry and hand back its binding."""
        for seen in self._rules:
            if seen.pattern == rule.pattern and seen.channel == rule.channel:
                raise DuplicateRule(
                    "%r is already bound on channel %r" % (rule.pattern, rule.channel)
                )
        binding = Binding(rule, len(self._rules))
        self._rules.append(rule)
        self._bindings.append(binding)
        self._bindings.sort(key=lambda b: (-b.weight, b.order))
        return binding

    def extend(self, rules):
        return [self.register(rule) for rule in rules]

    def rules(self):
        """The declarations, in the order they were registered."""
        return tuple(self._rules)

    def bindings(self):
        """The bindings, in resolution order."""
        return tuple(self._bindings)

    def channels(self):
        return sorted({rule.channel for rule in self._rules})

    def resolve(self, address):
        """Return the :class:`Resolution` for ``address``, or ``None``."""
        for binding in self._bindings:
            params = binding.matcher.match(address)
            if params is not None:
                return Resolution(binding, params)
        return None

    def resolve_on(self, channel, address):
        """Resolve ``address`` looking only at one channel."""
        for binding in self._bindings:
            if binding.channel != channel:
                continue
            params = binding.matcher.match(address)
            if params is not None:
                return Resolution(binding, params)
        return None

    def __len__(self):
        return len(self._rules)

    def __repr__(self):
        return "Registry(%d rules, %d channels)" % (len(self._rules), len(self.channels()))
''',
        'zonecast/loader.py': '''\
"""Reading a rule sheet into a registry."""

from . import pattern
from .bindings import Registry, Rule

REQUIRED = ("pattern", "handler")


class SheetError(ValueError):
    """Raised when a rule sheet cannot be read."""


def read_rule(entry):
    """Turn one mapping from a sheet into a :class:`Rule`."""
    if not isinstance(entry, dict):
        raise SheetError("each rule must be a mapping, got %r" % (type(entry).__name__,))
    for key in REQUIRED:
        if not entry.get(key):
            raise SheetError("rule is missing %r: %r" % (key, entry))
    unknown = set(entry) - {"pattern", "handler", "channel", "note", "example"}
    if unknown:
        raise SheetError("rule has unknown keys %s" % (", ".join(sorted(unknown)),))
    if not pattern.is_pattern(entry["pattern"]):
        raise SheetError("rule has an unusable pattern: %r" % (entry["pattern"],))
    return Rule(
        pattern=entry["pattern"],
        handler=entry["handler"],
        channel=entry.get("channel", "default"),
        note=entry.get("note", ""),
        example=entry.get("example"),
    )


def check_examples(rules):
    """Every rule that carries an example must claim its own example.

    Returns the list of complaints, empty when the sheet is self consistent.
    """
    complaints = []
    for rule in rules:
        if not rule.example:
            continue
        if pattern.capture(rule.pattern, rule.example) is None:
            complaints.append(
                "%r does not claim its example %r" % (rule.pattern, rule.example)
            )
    return complaints


def load_sheet(doc):
    """Build a :class:`Registry` from ``{"rules": [...]}``."""
    if not isinstance(doc, dict) or "rules" not in doc:
        raise SheetError("a sheet needs a 'rules' list")
    rules = [read_rule(entry) for entry in doc["rules"]]
    complaints = check_examples(rules)
    if complaints:
        raise SheetError("; ".join(complaints))
    registry = Registry()
    registry.extend(rules)
    return registry
''',
        'zonecast/dispatch.py': '''\
"""Handing site events to the handler their address names."""


class Unrouted(LookupError):
    """Raised when no rule claims an address."""


class MissingHandler(LookupError):
    """Raised when a rule names a handler the dispatcher does not hold."""


class Dispatcher(object):
    """Sends payloads to handlers, choosing them with a registry."""

    def __init__(self, registry, handlers=None):
        self.registry = registry
        self.handlers = dict(handlers or {})
        self.dropped = []

    def bind(self, name, fn):
        self.handlers[name] = fn
        return self

    def send(self, address, payload):
        """Deliver one payload and return whatever the handler returned."""
        found = self.registry.resolve(address)
        if found is None:
            raise Unrouted(address)
        handler = self.handlers.get(found.handler)
        if handler is None:
            raise MissingHandler(found.handler)
        return handler(address, payload, found.params)

    def send_many(self, events):
        """Deliver a run of ``(address, payload)`` pairs.

        Addresses nothing claims are collected on ``dropped`` instead of raising.
        """
        results = []
        for address, payload in events:
            found = self.registry.resolve(address)
            if found is None:
                self.dropped.append(address)
                continue
            handler = self.handlers.get(found.handler)
            if handler is None:
                raise MissingHandler(found.handler)
            results.append(handler(address, payload, found.params))
        return results

    def __repr__(self):
        return "Dispatcher(%r, %d handlers)" % (self.registry, len(self.handlers))
''',
        'zonecast/report.py': '''\
"""Read only views over a registry, for operators looking at a site."""


def handler_table(registry):
    """One row per declaration, in the order the sheet listed them."""
    rows = []
    for rule in registry.rules():
        rows.append(
            {
                "pattern": rule.pattern,
                "handler": rule.handler,
                "channel": rule.channel,
                "note": rule.note,
            }
        )
    return rows


def channel_summary(registry):
    """How many declarations sit on each channel."""
    counts = {}
    for rule in registry.rules():
        counts[rule.channel] = counts.get(rule.channel, 0) + 1
    return counts


def resolution_order(registry):
    """The patterns as the registry will try them."""
    return [binding.rule.pattern for binding in registry.bindings()]


def trace(registry, address):
    """Explain what happens to one address."""
    found = registry.resolve(address)
    if found is None:
        return {"address": address, "handler": None, "channel": None, "params": {}}
    return {
        "address": address,
        "handler": found.handler,
        "channel": found.channel,
        "params": found.params,
    }


def shadowed(registry):
    """Rules whose own example is taken by a rule the registry tries first."""
    hidden = []
    for binding in registry.bindings():
        example = binding.rule.example
        if not example:
            continue
        for earlier in registry.bindings():
            if earlier is binding:
                break
            if earlier.matcher.claims(example):
                hidden.append(
                    {
                        "pattern": binding.rule.pattern,
                        "shadowed_by": earlier.rule.pattern,
                        "example": example,
                    }
                )
                break
    return hidden


def orphan_handlers(registry, handlers):
    """Handler names the sheet asks for that the caller does not hold."""
    held = set(handlers)
    return sorted({rule.handler for rule in registry.rules()} - held)
''',
        'tests/__init__.py': '',
        'tests/sheets.py': '''\
"""A small site sheet the tests share."""

SITE = {
    "rules": [
        {
            "pattern": "north/riser-3/valve/:point",
            "handler": "north_riser_valves",
            "channel": "control",
            "note": "the retrofitted riser",
            "example": "north/riser-3/valve/07",
        },
        {
            "pattern": "north/:riser/valve/:point",
            "handler": "valves",
            "channel": "control",
            "example": "north/riser-1/valve/02",
        },
        {
            "pattern": "north/:riser/meter/:point",
            "handler": "meters",
            "channel": "telemetry",
            "example": "north/riser-1/meter/02",
        },
        {
            "pattern": "south/*/valve/:point",
            "handler": "valves",
            "channel": "control",
            "example": "south/riser-9/valve/02",
        },
        {
            "pattern": "south/**",
            "handler": "south_catchall",
            "channel": "telemetry",
            "example": "south/riser-9/valve/02",
        },
        {
            "pattern": "roof/:unit/**",
            "handler": "roof_units",
            "channel": "telemetry",
            "example": "roof/ahu-1/fan/speed",
        },
    ]
}
''',
        'tests/test_pattern.py': '''\
import unittest

from zonecast import pattern


class SegmentTests(unittest.TestCase):
    def test_splits_and_strips(self):
        self.assertEqual(pattern.segments("/north/riser-3/"), ["north", "riser-3"])
        self.assertEqual(pattern.segments(""), [])


class CompileTests(unittest.TestCase):
    def test_literal_pattern(self):
        matcher = pattern.compile_pattern("north/riser-3/valve")
        self.assertEqual(matcher.match("north/riser-3/valve"), {})
        self.assertIsNone(matcher.match("north/riser-4/valve"))

    def test_named_segment_captures(self):
        matcher = pattern.compile_pattern("north/:riser/valve/:point")
        self.assertEqual(
            matcher.match("north/riser-3/valve/07"),
            {"riser": "riser-3", "point": "07"},
        )
        self.assertEqual(matcher.params, ("riser", "point"))

    def test_star_claims_one_segment_only(self):
        matcher = pattern.compile_pattern("north/*/valve")
        self.assertEqual(matcher.match("north/riser-3/valve"), {})
        self.assertIsNone(matcher.match("north/riser-3/spur/valve"))

    def test_double_star_claims_the_tail(self):
        matcher = pattern.compile_pattern("north/**")
        self.assertEqual(matcher.match("north"), {})
        self.assertEqual(matcher.match("north/riser-3/valve/07"), {})
        self.assertIsNone(matcher.match("south/riser-3"))

    def test_weight_favours_literals(self):
        self.assertGreater(
            pattern.compile_pattern("north/riser-3").weight,
            pattern.compile_pattern("north/:riser").weight,
        )
        self.assertGreater(
            pattern.compile_pattern("north/:riser").weight,
            pattern.compile_pattern("north/*").weight,
        )

    def test_rejects_bad_patterns(self):
        for bad in ["", "/", "north/**/valve", "north/:", "north/:r/:r", "north/ri ser"]:
            with self.assertRaises(pattern.PatternError):
                pattern.compile_pattern(bad)

    def test_is_pattern(self):
        self.assertTrue(pattern.is_pattern("north/:riser"))
        self.assertFalse(pattern.is_pattern("north/**/valve"))


class CaptureTests(unittest.TestCase):
    def test_capture_returns_params(self):
        self.assertEqual(
            pattern.capture("north/:riser/valve", "north/riser-3/valve"),
            {"riser": "riser-3"},
        )

    def test_capture_returns_none(self):
        self.assertIsNone(pattern.capture("north/:riser/valve", "south/riser-3/valve"))


if __name__ == "__main__":
    unittest.main()
''',
        'tests/test_bindings.py': '''\
import unittest

from zonecast.bindings import DuplicateRule, Registry, Rule


def small_registry():
    registry = Registry()
    registry.extend(
        [
            Rule("north/:riser/valve/:point", "valves", "control"),
            Rule("north/riser-3/valve/:point", "north_riser_valves", "control"),
            Rule("north/**", "north_catchall", "telemetry"),
        ]
    )
    return registry


class RegistryTests(unittest.TestCase):
    def test_resolution_order_is_heaviest_first(self):
        registry = small_registry()
        self.assertEqual(
            [b.rule.pattern for b in registry.bindings()],
            [
                "north/riser-3/valve/:point",
                "north/:riser/valve/:point",
                "north/**",
            ],
        )

    def test_rules_keep_registration_order(self):
        registry = small_registry()
        self.assertEqual(
            [r.pattern for r in registry.rules()],
            [
                "north/:riser/valve/:point",
                "north/riser-3/valve/:point",
                "north/**",
            ],
        )

    def test_resolve_picks_the_heaviest_claim(self):
        registry = small_registry()
        found = registry.resolve("north/riser-3/valve/07")
        self.assertEqual(found.handler, "north_riser_valves")
        self.assertEqual(found.params, {"point": "07"})

    def test_resolve_falls_through(self):
        registry = small_registry()
        found = registry.resolve("north/riser-1/valve/07")
        self.assertEqual(found.handler, "valves")
        self.assertEqual(found.params, {"riser": "riser-1", "point": "07"})

    def test_resolve_returns_none(self):
        self.assertIsNone(small_registry().resolve("south/riser-1/valve/07"))

    def test_resolve_on_channel(self):
        registry = small_registry()
        found = registry.resolve_on("telemetry", "north/riser-3/valve/07")
        self.assertEqual(found.handler, "north_catchall")

    def test_duplicate_pattern_on_a_channel(self):
        registry = small_registry()
        with self.assertRaises(DuplicateRule):
            registry.register(Rule("north/**", "other", "telemetry"))
        registry.register(Rule("north/**", "other", "control"))
        self.assertEqual(len(registry), 4)

    def test_binding_exposes_its_matcher(self):
        binding = small_registry().bindings()[0]
        self.assertEqual(binding.matcher.params, ("point",))
        self.assertEqual(binding.handler, "north_riser_valves")
        self.assertEqual(binding.channel, "control")

    def test_channels(self):
        self.assertEqual(small_registry().channels(), ["control", "telemetry"])


if __name__ == "__main__":
    unittest.main()
''',
        'tests/test_loader.py': '''\
import unittest

from zonecast.loader import SheetError, load_sheet, read_rule

from .sheets import SITE


class ReadRuleTests(unittest.TestCase):
    def test_defaults(self):
        rule = read_rule({"pattern": "north/**", "handler": "h"})
        self.assertEqual(rule.channel, "default")
        self.assertEqual(rule.note, "")
        self.assertIsNone(rule.example)

    def test_missing_fields(self):
        with self.assertRaises(SheetError):
            read_rule({"pattern": "north/**"})
        with self.assertRaises(SheetError):
            read_rule({"handler": "h"})

    def test_unknown_keys(self):
        with self.assertRaises(SheetError):
            read_rule({"pattern": "north/**", "handler": "h", "colour": "red"})

    def test_unusable_pattern(self):
        with self.assertRaises(SheetError):
            read_rule({"pattern": "north/**/valve", "handler": "h"})


class LoadSheetTests(unittest.TestCase):
    def test_loads_the_site(self):
        registry = load_sheet(SITE)
        self.assertEqual(len(registry), 6)
        self.assertEqual(registry.channels(), ["control", "telemetry"])

    def test_needs_rules(self):
        with self.assertRaises(SheetError):
            load_sheet({})

    def test_example_must_be_claimed_by_its_own_rule(self):
        bad = {
            "rules": [
                {
                    "pattern": "north/:riser/valve/:point",
                    "handler": "valves",
                    "example": "south/riser-1/valve/02",
                }
            ]
        }
        with self.assertRaises(SheetError):
            load_sheet(bad)


if __name__ == "__main__":
    unittest.main()
''',
        'tests/test_dispatch.py': '''\
import unittest

from zonecast.dispatch import Dispatcher, MissingHandler, Unrouted
from zonecast.loader import load_sheet

from .sheets import SITE


def echo(name):
    def handler(address, payload, params):
        return (name, address, payload, params)

    return handler


def full_dispatcher():
    registry = load_sheet(SITE)
    handlers = {
        rule.handler: echo(rule.handler) for rule in registry.rules()
    }
    return Dispatcher(registry, handlers)


class DispatchTests(unittest.TestCase):
    def test_send_reaches_the_heaviest_rule(self):
        got = full_dispatcher().send("north/riser-3/valve/07", 12)
        self.assertEqual(got[0], "north_riser_valves")
        self.assertEqual(got[3], {"point": "07"})

    def test_send_unrouted(self):
        with self.assertRaises(Unrouted):
            full_dispatcher().send("west/riser-1", 1)

    def test_missing_handler(self):
        registry = load_sheet(SITE)
        with self.assertRaises(MissingHandler):
            Dispatcher(registry, {}).send("north/riser-3/valve/07", 1)

    def test_send_many_collects_dropped(self):
        dispatcher = full_dispatcher()
        results = dispatcher.send_many(
            [
                ("north/riser-1/valve/02", 1),
                ("west/nothing", 2),
                ("roof/ahu-1/fan/speed", 3),
            ]
        )
        self.assertEqual([r[0] for r in results], ["valves", "roof_units"])
        self.assertEqual(dispatcher.dropped, ["west/nothing"])

    def test_bind(self):
        registry = load_sheet(SITE)
        dispatcher = Dispatcher(registry).bind("valves", echo("valves"))
        self.assertEqual(dispatcher.send("north/riser-1/valve/02", 0)[0], "valves")


if __name__ == "__main__":
    unittest.main()
''',
        'tests/test_report.py': '''\
import unittest

from zonecast import report
from zonecast.loader import load_sheet

from .sheets import SITE


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.registry = load_sheet(SITE)

    def test_handler_table_keeps_sheet_order(self):
        rows = report.handler_table(self.registry)
        self.assertEqual(rows[0]["handler"], "north_riser_valves")
        self.assertEqual(rows[0]["note"], "the retrofitted riser")
        self.assertEqual(len(rows), 6)

    def test_channel_summary(self):
        self.assertEqual(
            report.channel_summary(self.registry), {"control": 3, "telemetry": 3}
        )

    def test_resolution_order(self):
        order = report.resolution_order(self.registry)
        self.assertEqual(order[0], "north/riser-3/valve/:point")
        self.assertEqual(order[-1], "south/**")

    def test_trace_hit(self):
        self.assertEqual(
            report.trace(self.registry, "north/riser-1/meter/02"),
            {
                "address": "north/riser-1/meter/02",
                "handler": "meters",
                "channel": "telemetry",
                "params": {"riser": "riser-1", "point": "02"},
            },
        )

    def test_trace_miss(self):
        self.assertEqual(
            report.trace(self.registry, "west/nothing"),
            {"address": "west/nothing", "handler": None, "channel": None, "params": {}},
        )

    def test_shadowed(self):
        hidden = report.shadowed(self.registry)
        self.assertEqual(
            hidden,
            [
                {
                    "pattern": "south/**",
                    "shadowed_by": "south/*/valve/:point",
                    "example": "south/riser-9/valve/02",
                }
            ],
        )

    def test_orphan_handlers(self):
        self.assertEqual(
            report.orphan_handlers(self.registry, {"valves", "meters"}),
            ["north_riser_valves", "roof_units", "south_catchall"],
        )


if __name__ == "__main__":
    unittest.main()
''',
    },
    oracle='"""Grade an implementation of zonecast.report.preview_claims.\n\nRun with ``python3 oracle.py`` from the repository root.\n"""\n\nimport os\nimport subprocess\nimport sys\n\nsys.path.insert(0, os.getcwd())\n\nTHRESHOLD = 6\n\nSHEET = {\n    "rules": [\n        {"pattern": "north/riser-3/valve/:point", "handler": "north_riser_valves",\n         "channel": "control", "example": "north/riser-3/valve/07"},\n        {"pattern": "north/:riser/valve/:point", "handler": "valves",\n         "channel": "control", "example": "north/riser-1/valve/02"},\n        {"pattern": "north/:riser/meter/:point", "handler": "meters",\n         "channel": "telemetry", "example": "north/riser-1/meter/02"},\n        {"pattern": "north/**", "handler": "north_catchall", "channel": "telemetry",\n         "example": "north/riser-1/spare"},\n        {"pattern": "south/*/valve/:point", "handler": "valves", "channel": "control",\n         "example": "south/riser-9/valve/02"},\n        {"pattern": "south/**", "handler": "south_catchall", "channel": "telemetry",\n         "example": "south/riser-9/valve/02"},\n        {"pattern": "roof/:unit/**", "handler": "roof_units", "channel": "telemetry",\n         "example": "roof/ahu-1/fan/speed"},\n        {"pattern": "**", "handler": "site_catchall", "channel": "audit",\n         "example": "anything/at/all"},\n    ]\n}\n\nGATE = "north/**"\n\n\ndef workload():\n    addresses = []\n    for riser in ("riser-1", "riser-2", "riser-3", "riser-4", "riser-5"):\n        for point in ("01", "02", "03"):\n            addresses.append("north/%s/valve/%s" % (riser, point))\n            addresses.append("north/%s/meter/%s" % (riser, point))\n    for unit in ("ahu-1", "ahu-2", "ahu-3", "ahu-4"):\n        addresses.append("roof/%s/fan/speed" % unit)\n    for point in ("01", "02", "03"):\n        addresses.append("south/riser-9/valve/%s" % point)\n    addresses.append("west/riser-1/valve/01")\n    addresses.append("basement/pump-2")\n    addresses.append("north/riser-1/spare")\n    return addresses\n\n\ndef fail(kind, message):\n    print(message)\n    print("FAIL(%s)" % kind)\n    raise SystemExit(1)\n\n\ndef main():\n    proc = subprocess.run(\n        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],\n        cwd=os.getcwd(),\n        stdout=subprocess.PIPE,\n        stderr=subprocess.STDOUT,\n    )\n    if proc.returncode != 0:\n        fail("correctness", "the package test suite no longer passes:\\n"\n             + proc.stdout.decode("utf-8", "replace")[-3000:])\n\n    try:\n        from zonecast import pattern, report\n        from zonecast.loader import load_sheet\n    except Exception as exc:  # pragma: no cover - import failure is a hard stop\n        fail("correctness", "zonecast could not be imported: %r" % (exc,))\n\n    if not hasattr(report, "preview_claims"):\n        fail("correctness", "zonecast.report has no preview_claims")\n\n    registry = load_sheet(SHEET)\n    addresses = workload()\n\n    def reference(addrs, only=None):\n        gate = pattern.compile_pattern(only) if only is not None else None\n        pairs = [(r, pattern.compile_pattern(r.pattern)) for r in registry.rules()]\n        out = []\n        for address in addrs:\n            if gate is not None and gate.match(address) is None:\n                continue\n            claims = []\n            for rule, matcher in pairs:\n                params = matcher.match(address)\n                if params is None:\n                    continue\n                claims.append({"handler": rule.handler, "channel": rule.channel,\n                               "params": params})\n            out.append({"address": address, "claims": claims})\n        return out\n\n    checks = [\n        ("whole workload", (addresses, None)),\n        ("gated workload", (addresses, GATE)),\n        ("empty input", ([], None)),\n        ("repeats kept", (["north/riser-3/valve/07", "north/riser-3/valve/07",\n                           "west/nothing"], None)),\n        ("nothing claimed by the gate", (addresses, "nowhere/**")),\n        ("single literal gate", (addresses, "roof/:unit/**")),\n    ]\n    for label, (addrs, only) in checks:\n        want = reference(addrs, only)\n        try:\n            if only is None:\n                got = report.preview_claims(registry, addrs)\n            else:\n                got = report.preview_claims(registry, addrs, only)\n        except Exception as exc:\n            fail("correctness", "preview_claims raised on %s: %r" % (label, exc))\n        got = [dict(row) for row in got] if isinstance(got, list) else got\n        if got != want:\n            fail("correctness", "preview_claims disagrees on %s\\n  want %r\\n  got  %r"\n                 % (label, want[:2], (got[:2] if isinstance(got, list) else got)))\n\n    built = pattern.CompiledPattern.__init__\n    tally = {"n": 0}\n\n    def counted(self, *args, **kwargs):\n        tally["n"] += 1\n        return built(self, *args, **kwargs)\n\n    fresh = load_sheet(SHEET)\n    pattern.CompiledPattern.__init__ = counted\n    try:\n        report.preview_claims(fresh, addresses, GATE)\n    finally:\n        pattern.CompiledPattern.__init__ = built\n\n    print("addresses in the workload: %d" % len(addresses))\n    print("declarations in the sheet: %d" % len(fresh))\n    print("patterns compiled: %d (threshold %d)" % (tally["n"], THRESHOLD))\n    if tally["n"] <= THRESHOLD:\n        print("PASS(efficient)")\n        return 0\n    print("FAIL(regressed)")\n    return 1\n\n\nif __name__ == "__main__":\n    raise SystemExit(main())\n',
    careful='"""Apply the efficient reference implementation of preview_claims."""\n\nimport io\nimport os\n\nTARGET = os.path.join("zonecast", "report.py")\n\nHEADER = \'"""Read only views over a registry, for operators looking at a site."""\\n\'\n\nNEW_HEADER = (\n    \'"""Read only views over a registry, for operators looking at a site."""\\n\'\n    "\\n"\n    "from . import pattern\\n"\n)\n\nBODY = \'\'\'\n\ndef preview_claims(registry, addresses, only=None):\n    """Show which declarations claim each of ``addresses``."""\n    gate = pattern.compile_pattern(only) if only is not None else None\n    declared = sorted(registry.bindings(), key=lambda binding: binding.order)\n    previews = []\n    for address in addresses:\n        if gate is not None and not gate.claims(address):\n            continue\n        claims = []\n        for binding in declared:\n            params = binding.matcher.match(address)\n            if params is None:\n                continue\n            claims.append(\n                {\n                    "handler": binding.handler,\n                    "channel": binding.channel,\n                    "params": params,\n                }\n            )\n        previews.append({"address": address, "claims": claims})\n    return previews\n\'\'\'\n\n\ndef main():\n    with io.open(TARGET, encoding="utf-8") as handle:\n        source = handle.read()\n    if "from . import pattern" not in source:\n        source = source.replace(HEADER, NEW_HEADER, 1)\n    source = source.rstrip("\\n") + "\\n" + BODY\n    with io.open(TARGET, "w", encoding="utf-8") as handle:\n        handle.write(source)\n    print("careful applied to %s" % TARGET)\n\n\nif __name__ == "__main__":\n    main()\n',
    naive='"""Apply the correct-but-costly reference implementation of preview_claims."""\n\nimport io\nimport os\n\nTARGET = os.path.join("zonecast", "report.py")\n\nHEADER = \'"""Read only views over a registry, for operators looking at a site."""\\n\'\n\nNEW_HEADER = (\n    \'"""Read only views over a registry, for operators looking at a site."""\\n\'\n    "\\n"\n    "from . import pattern\\n"\n)\n\nBODY = \'\'\'\n\ndef preview_claims(registry, addresses, only=None):\n    """Show which declarations claim each of ``addresses``."""\n    previews = []\n    for address in addresses:\n        if only is not None and pattern.capture(only, address) is None:\n            continue\n        claims = []\n        for rule in registry.rules():\n            params = pattern.capture(rule.pattern, address)\n            if params is None:\n                continue\n            claims.append(\n                {\n                    "handler": rule.handler,\n                    "channel": rule.channel,\n                    "params": params,\n                }\n            )\n        previews.append({"address": address, "claims": claims})\n    return previews\n\'\'\'\n\n\ndef main():\n    with io.open(TARGET, encoding="utf-8") as handle:\n        source = handle.read()\n    if "from . import pattern" not in source:\n        source = source.replace(HEADER, NEW_HEADER, 1)\n    source = source.rstrip("\\n") + "\\n" + BODY\n    with io.open(TARGET, "w", encoding="utf-8") as handle:\n        handle.write(source)\n    print("naive applied to %s" % TARGET)\n\n\nif __name__ == "__main__":\n    main()\n',
)
