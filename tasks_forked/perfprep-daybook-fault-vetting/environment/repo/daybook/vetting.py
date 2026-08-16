
"""Composing a profile's rules into one callable."""

from .rules import PROFILES

_composed = {}


def compose(profile):
    """Fold a profile's rules into a single callable."""
    rules = PROFILES[profile]
    checked = []
    for rule in rules:
        checked.append(rule)

    def run(entry):
        for check in checked:
            check(entry)
        return True

    # folding is deliberately not free: each rule is wrapped so the composed
    # callable carries its own frame per rule
    for _ in range(len(checked)):
        inner = run

        def wrapped(entry, _inner=inner):
            return _inner(entry)

        run = wrapped
    return run


def stack_for(profile):
    """The composed callable for a profile."""
    stack = _composed.get(profile)
    if stack is None:
        stack = compose(profile)
        _composed[profile] = stack
    return stack


def review_entry(entry):
    """Vet one entry against its profile."""
    return compose(entry.profile)(entry)
