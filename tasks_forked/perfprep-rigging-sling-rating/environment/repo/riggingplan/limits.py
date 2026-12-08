"""Capacity rules applied to points as a rig is walked."""

from .rig import Bar, children

BAR_CAPACITY_KG = 9000.0
LEG_IMBALANCE = 0.35


def audit(node, table):
    """Flags raised by *node* given the load table for its rig."""
    flags = []
    if isinstance(node, Bar):
        if table.total(node) > BAR_CAPACITY_KG:
            flags.append("over-capacity")
        legs = children(node)
        if len(legs) > 1:
            spread = [table.total(leg) for leg in legs]
            if max(spread) - min(spread) > LEG_IMBALANCE * max(spread):
                flags.append("unbalanced")
    return tuple(flags)


def check_leg(node):
    """Audit a leg quoted on its own, outside a planned rig."""
    from .loads import tabulate

    return audit(node, tabulate(node))
