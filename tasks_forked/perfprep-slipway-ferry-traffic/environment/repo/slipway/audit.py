
"""Auditing the journal."""


def replay(terminal, kind=None):
    """Every recorded movement, optionally narrowed to one kind of vessel."""
    return [m for m in terminal.walk() if kind is None or m.kind == kind]


def first_crossing(terminal, vessel):
    """When a vessel first moved."""
    for movement in terminal.walk():
        if movement.vessel == vessel:
            return movement.at
    return None


def vessels(terminal, kind=None):
    """Which vessels appear in the journal, in first-seen order."""
    seen = []
    for movement in replay(terminal, kind):
        if movement.vessel not in seen:
            seen.append(movement.vessel)
    return seen
