"""Navigation rail rendering."""


def rail_lines(store, limit=None):
    """Format the store's rail rows as `tag (count)` lines."""
    rows = store.rail()
    if limit is not None:
        rows = rows[:limit]
    return ["%s (%d)" % (tag, count) for tag, count in rows]
