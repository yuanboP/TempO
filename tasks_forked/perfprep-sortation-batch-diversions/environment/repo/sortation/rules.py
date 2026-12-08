"""Diversion rules.

A diversion says "parcels for these destinations go somewhere other than the
chute the normal masks would pick", usually because a lane is shut, a customs
hold is on, or a depot has asked for its volume on a different belt.
"""

from .masks import mask_matches


class Diversion:
    """A standing override for a set of destinations."""

    __slots__ = ("when", "to_chute", "reason")

    def __init__(self, when, to_chute, reason):
        self.when = when
        self.to_chute = to_chute
        self.reason = reason

    def __repr__(self):
        return "Diversion(%r, %r, %r)" % (self.when, self.to_chute, self.reason)


def explain_diversions(diversions, destination):
    """Lines describing every rule that fires for one destination."""
    lines = []
    for rule in diversions:
        if mask_matches(rule.when, destination):
            lines.append("%s -> %s (%s)" % (rule.when, rule.to_chute, rule.reason))
    return lines


def targets(diversions):
    """The chute codes the given rules can send parcels to."""
    seen = []
    for rule in diversions:
        if rule.to_chute not in seen:
            seen.append(rule.to_chute)
    return seen
