"""Yard configuration."""

from dataclasses import dataclass, field

from .rules import Rule


@dataclass
class Yard:
    """A sortation site: its lanes and the rules that feed them."""

    code: str
    fallback_lane: str
    base_rules: tuple = ()
    class_rules: dict = field(default_factory=dict)

    def rules_for_class(self, service_class):
        return tuple(self.class_rules.get(service_class, ()))


def demo_yard():
    """The reference layout used by the sortation tests."""
    base = (
        Rule("oversize", "weight_g", "gt", 30000, "MANUAL", priority=5),
        Rule("valuables", "declared_value", "gt", 50000, "VAULT", priority=8),
        Rule("glass", "fragile", "true", None, "PAD", priority=12),
    )
    per_class = {
        "overnight": (
            Rule("air-north", "district", "prefix", "NR", "AIR1", priority=20),
            Rule("air-rest", "weight_g", "le", 2000, "AIR2", priority=30),
        ),
        "ground": (
            Rule("gnd-west", "district", "prefix", "WV", "G12", priority=20),
            Rule("gnd-light", "weight_g", "le", 5000, "G07", priority=35),
        ),
        "bulk": (
            Rule("bulk-pallet", "weight_g", "ge", 15000, "PLT", priority=15),
            Rule("bulk-sack", "weight_g", "ge", 6000, "SCK", priority=25),
        ),
        "returns": (
            Rule("rtn-valued", "declared_value", "ge", 1000, "RTN1", priority=18),
        ),
    }
    return Yard("BX4", "SPILL", base, per_class)
