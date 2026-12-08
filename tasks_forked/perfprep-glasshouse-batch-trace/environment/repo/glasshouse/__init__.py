"""glasshouse -- a small climate rule engine for a multi-bay greenhouse.

Readings arrive tagged; a rule book decides which bay controllers to poke.
"""

from .selectors import Selector, SelectorError, compile_selector, normalise_tags
from .rules import DuplicateRule, Rule, RuleBook, matches
from .readings import Reading, from_rows
from .dispatch import Action, dispatch, dispatch_all, first_action
from .presets import HOUSE_RULES, house_book
from . import audit, preview

__all__ = [
    "Selector",
    "SelectorError",
    "compile_selector",
    "normalise_tags",
    "Rule",
    "RuleBook",
    "DuplicateRule",
    "matches",
    "Reading",
    "from_rows",
    "Action",
    "dispatch",
    "dispatch_all",
    "first_action",
    "HOUSE_RULES",
    "house_book",
    "audit",
    "preview",
]

__version__ = "0.6.2"
