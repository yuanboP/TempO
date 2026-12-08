"""codebook -- survey codebooks: conditions, skip logic, scales, edit rules.

A codebook carries condition strings written in a small language::

    age >= 18 and region in ['north', 'east']
    missing(income) or income < 0

:func:`~codebook.rules.holds` answers "does this condition hold for this
record?"; :mod:`codebook.routing` and :mod:`codebook.scoring` use conditions
to pick branches and populations.
"""

from .audit import completion, missingness, value_counts
from .plan import MISSING, ParseError, Plan, compile_plan, plan_for
from .preflight import check_codebook, check_rule
from .routing import Step, branch_counts, reachable, route_wave
from .rules import Rule, active_rules, by_severity, holds, load_rules
from .scoring import Scale, population_size, score_record, score_wave
from .tokens import LexError, tokenize

__version__ = "0.6.2"

__all__ = [
    "MISSING",
    "LexError",
    "ParseError",
    "Plan",
    "Rule",
    "Scale",
    "Step",
    "active_rules",
    "branch_counts",
    "by_severity",
    "check_codebook",
    "check_rule",
    "compile_plan",
    "completion",
    "holds",
    "load_rules",
    "missingness",
    "plan_for",
    "population_size",
    "reachable",
    "route_wave",
    "score_record",
    "score_wave",
    "tokenize",
    "value_counts",
]
