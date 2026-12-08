
"""Small ordering helpers shared by the report builders."""


def distinct(items):
    """Return *items* with later repeats dropped, first order kept."""
    seen = set()
    ordered = []
    for item in items:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered
