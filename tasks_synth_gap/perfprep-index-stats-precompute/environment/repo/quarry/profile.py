"""Per-column profiles for the explain display."""


class ColumnProfile:
    """Display facts for one column."""

    def __init__(self, name, kind, variety):
        self.name = name
        self.kind = kind
        self.variety = variety


def build_profiles(columns, rows):
    """Build a ColumnProfile for each column."""
    profiles = []
    for index, name in enumerate(columns):
        seen = set()
        for row in rows:
            seen.add(row[index])
        profiles.append(ColumnProfile(name, _kind(seen), len(seen)))
    return profiles


def _kind(values):
    """Classify a column by the values it holds."""
    kinds = {type(value).__name__ for value in values if value is not None}
    if not kinds:
        return "empty"
    if kinds <= {"int"}:
        return "int"
    if kinds <= {"int", "float"}:
        return "number"
    if kinds == {"str"}:
        return "text"
    return "mixed"
