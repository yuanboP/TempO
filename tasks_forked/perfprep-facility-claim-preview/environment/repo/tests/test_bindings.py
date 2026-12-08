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
