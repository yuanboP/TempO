"""grove -- rule driven irrigation for nursery beds.

    >>> from grove import load_ruleset, evaluate
    >>> ruleset = load_ruleset("when moisture < 30 then water 6\\notherwise hold")
    >>> evaluate(ruleset, Reading(moisture=12, temp=20))
    (0, 'water', 6)
"""

from .dsl import RuleError
from .rules import Ruleset, check, evaluate, load_ruleset
from .registry import REGISTRY, RulesetRegistry, resolve
from .zones import Reading, Zone, by_id
from .config import ConfigError, load_site
from .scheduler import Order, Scheduler, summarise_demand, wettest_first, zones_on_hold

__all__ = [
    "REGISTRY",
    "ConfigError",
    "Order",
    "Reading",
    "RuleError",
    "Ruleset",
    "RulesetRegistry",
    "Scheduler",
    "Zone",
    "by_id",
    "check",
    "evaluate",
    "load_ruleset",
    "load_site",
    "resolve",
    "summarise_demand",
    "wettest_first",
    "zones_on_hold",
]
