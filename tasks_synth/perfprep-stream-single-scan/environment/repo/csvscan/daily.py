
"""The daily report."""

from .scan import Count, Sum, scan


def totals(source, column):
    """Row count and column total, from one read."""
    rows, total = scan(source, [Count(), Sum(column)])
    return {"rows": rows, "total": total}
