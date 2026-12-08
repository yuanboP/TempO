"""Wave-level audit reports."""


def missingness(records, fields):
    """Return how many records leave each of ``fields`` unanswered."""
    counts = {name: 0 for name in fields}
    for record in records:
        for name in fields:
            if name not in record:
                counts[name] += 1
    return counts


def completion(records, fields):
    """Return the share of ``fields`` answered by each record."""
    if not fields:
        return [1.0 for _ in records]
    shares = []
    for record in records:
        answered = sum(1 for name in fields if name in record)
        shares.append(answered / len(fields))
    return shares


def value_counts(records, name):
    """Return how often each answer to ``name`` appears in ``records``."""
    counts = {}
    for record in records:
        if name in record:
            value = record[name]
            counts[value] = counts.get(value, 0) + 1
    return counts
