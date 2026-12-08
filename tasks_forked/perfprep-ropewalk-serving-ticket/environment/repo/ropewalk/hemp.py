"""Hemp figures taken off a lay tree."""

from ropewalk.marks import Yarn, iter_parts


def tally_yarn(yarn):
    """Fibre fathoms in one yarn: recorded length times ply."""
    return float(yarn.fathoms) * int(yarn.ply)


def yarn_run(node):
    """Yarn-run of a mark: fibre fathoms in that node and every part under it."""
    if isinstance(node, Yarn):
        return tally_yarn(node)
    total = 0.0
    for part in iter_parts(node):
        total += yarn_run(part)
    return total


def run_of(node):
    """Yarn-run of any mark in a lay tree."""
    return yarn_run(node)


def count_yarns(node):
    if isinstance(node, Yarn):
        return 1
    return sum(count_yarns(part) for part in iter_parts(node))


def count_kind(node, kind):
    n = 0
    if getattr(node, "kind", None) == kind:
        n += 1
    for part in iter_parts(node):
        n += count_kind(part, kind)
    return n
