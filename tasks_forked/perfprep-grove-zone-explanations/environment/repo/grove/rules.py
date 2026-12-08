"""Rulesets: parsed rule text bound to the source it came from."""

from . import dsl


class Ruleset:
    """A ruleset and the text it was written as."""

    __slots__ = ("source", "program")

    def __init__(self, source, program):
        self.source = source
        self.program = program

    @property
    def clauses(self):
        return self.program.clauses

    @property
    def fallback(self):
        return self.program.fallback

    @property
    def fallback_minutes(self):
        return self.program.fallback_minutes

    def __repr__(self):
        return "Ruleset(%d clauses)" % (len(self.program.clauses),)


def load_ruleset(source):
    """Read ruleset *source* and return a :class:`Ruleset`."""
    return Ruleset(source, dsl.parse(source))


def evaluate(ruleset, reading):
    """Return ``(clause_index, action, minutes)`` for *reading*.

    ``clause_index`` is ``-1`` when no clause held and the ``otherwise``
    action was used.
    """
    for index, clause in enumerate(ruleset.clauses):
        if clause.holds(reading):
            return index, clause.action, clause.minutes
    return -1, ruleset.fallback, ruleset.fallback_minutes


def check(source):
    """Return a list of problems found in *source*."""
    try:
        load_ruleset(source)
    except dsl.RuleError as exc:
        return [str(exc)]
    return []
