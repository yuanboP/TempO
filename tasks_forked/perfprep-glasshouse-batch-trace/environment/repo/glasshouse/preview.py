"""Operator-facing views over a rule book before it goes live."""

from .rules import matches


def sample_check(book):
    """Flag rules whose own documented sample tag sets they do not select.

    Every rule ships with a handful of sample tag sets that the author believed
    the expression covers.  Returns ``(rule_id, sample)`` pairs for the ones
    that turned out not to match.
    """
    broken = []
    for rule in book.rules:
        for sample in rule.samples:
            if not matches(rule.expr, sample):
                broken.append((rule.id, sample))
    return broken


def zone_summary(book):
    """Rule ids grouped by the zone they act on, in registration order."""
    summary = {}
    for rule in book.rules:
        summary.setdefault(rule.zone, []).append(rule.id)
    return summary


def action_table(book):
    """A flat table of ``(rule_id, zone, action, expression)`` rows."""
    return [(rule.id, rule.zone, rule.action, rule.expr) for rule in book.rules]
