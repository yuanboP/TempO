"""Maternal line arithmetic.

Line labels are written down differently by different breeders, so anything
that compares them folds them through :func:`normalise_line` first.
"""


def normalise_line(line):
    """Fold a maternal line label into its canonical form."""
    if not line:
        return None
    parts = str(line).strip().lower().replace("_", "-").split("-")
    parts = [part for part in parts if part]
    if not parts:
        return None
    return "-".join(parts)


def lines_overlap(first, second):
    """Say whether two line labels name the same maternal line."""
    first = normalise_line(first)
    second = normalise_line(second)
    return first is not None and first == second


def line_family(line):
    """Return the family a maternal line belongs to."""
    canonical = normalise_line(line)
    return canonical.split("-")[0] if canonical else None


def group_by_line(pairs):
    """Group ``(tag, line)`` pairs into ``{canonical line: [tags]}``."""
    groups = {}
    for tag, line in pairs:
        canonical = normalise_line(line)
        if canonical is None:
            continue
        groups.setdefault(canonical, []).append(tag)
    for tags in groups.values():
        tags.sort()
    return groups
