"""Turning readings into the actions the bay controllers should perform."""

from .selectors import normalise_tags


class Action:
    __slots__ = ("rule_id", "zone", "action", "reading_id")

    def __init__(self, rule_id, zone, action, reading_id):
        self.rule_id = rule_id
        self.zone = zone
        self.action = action
        self.reading_id = reading_id

    def __eq__(self, other):
        if not isinstance(other, Action):
            return NotImplemented
        return (
            self.rule_id == other.rule_id
            and self.zone == other.zone
            and self.action == other.action
            and self.reading_id == other.reading_id
        )

    def __repr__(self):
        return "Action(%r, %r, %r, %r)" % (
            self.rule_id,
            self.zone,
            self.action,
            self.reading_id,
        )


def dispatch(book, reading):
    """Every action the rule book asks for in response to one reading."""
    tags = normalise_tags(reading.tags)
    actions = []
    for rule in book.rules:
        if book.matcher_for(rule.id).test(tags):
            actions.append(Action(rule.id, rule.zone, rule.action, reading.id))
    return actions


def dispatch_all(book, readings):
    actions = []
    for reading in readings:
        actions.extend(dispatch(book, reading))
    return actions


def first_action(book, reading):
    """The action from the earliest registered rule that selects ``reading``."""
    tags = normalise_tags(reading.tags)
    for rule in book.rules:
        if book.matcher_for(rule.id).test(tags):
            return Action(rule.id, rule.zone, rule.action, reading.id)
    return None
