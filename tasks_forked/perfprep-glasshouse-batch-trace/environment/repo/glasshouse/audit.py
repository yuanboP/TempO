"""After-the-fact reports over a batch of readings."""

from .selectors import normalise_tags


def firing_counts(book, readings):
    """How many readings each rule selected, keyed by rule id."""
    counts = dict((rule.id, 0) for rule in book.rules)
    for reading in readings:
        tags = normalise_tags(reading.tags)
        for rule in book.rules:
            if book.matcher_for(rule.id).test(tags):
                counts[rule.id] += 1
    return counts


def idle_rules(book, readings):
    """Rule ids that no reading in the batch selected."""
    counts = firing_counts(book, readings)
    return [rule.id for rule in book.rules if counts[rule.id] == 0]


def busiest_zone(book, readings):
    counts = firing_counts(book, readings)
    totals = {}
    for rule in book.rules:
        totals[rule.zone] = totals.get(rule.zone, 0) + counts[rule.id]
    best = None
    for zone in book.zones():
        if best is None or totals[zone] > totals[best]:
            best = zone
    return best
