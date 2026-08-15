"""Plan and table display."""


def describe(store, name):
    """Render the column display for one table."""
    table = store.table(name)
    lines = ["%s (%d rows)" % (name, len(store.rows(name)))]
    for profile in table.profile:
        lines.append("  %-16s %-8s %d" % (profile.name, profile.kind, profile.variety))
    return "\n".join(lines)


def catalog(store):
    """Render the display for every loaded table."""
    return "\n\n".join(describe(store, name) for name in store.tables())
