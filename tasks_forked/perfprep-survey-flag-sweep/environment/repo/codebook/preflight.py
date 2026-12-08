"""Checks run once, when a codebook is loaded."""

from .plan import ParseError
from .rules import holds
from .tokens import LexError


def check_rule(rule, sample):
    """Return a problem string for ``rule``, or None when it looks usable.

    ``sample`` is a single made-up record; it is only there so a rule that
    parses but blows up on evaluation is caught at load time rather than
    halfway through a wave.
    """
    try:
        holds(rule.condition, sample)
    except (LexError, ParseError) as exc:
        return "%s: %s" % (rule.code, exc)
    except Exception as exc:  # pragma: no cover - defensive
        return "%s: %s" % (rule.code, exc)
    return None


def check_codebook(rules, sample):
    """Return the problems found across ``rules``, in rule order."""
    problems = []
    for rule in rules:
        problem = check_rule(rule, sample)
        if problem is not None:
            problems.append(problem)
    return problems
