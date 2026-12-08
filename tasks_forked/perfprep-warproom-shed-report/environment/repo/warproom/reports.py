"""Printable views built on top of dressing plans."""


def format_plan_table(plans):
    """Render plans as fixed-width rows for the shed noticeboard."""
    lines = ["PIECE      MODEL         ENDS  DENTS  SHEDS"]
    for plan in plans:
        lines.append(
            "%-10s %-12s %5d  %5d  %5d"
            % (plan.piece_id, plan.model, plan.warp_ends, plan.reed_dents,
               plan.sheds)
        )
    return "\n".join(lines)


def warp_totals(plans):
    """Warp ends per loom model across the given plans."""
    totals = {}
    for plan in plans:
        totals[plan.model] = totals.get(plan.model, 0) + plan.warp_ends
    return totals


def widest(plans, limit=3):
    """The widest plans first, at most *limit* of them."""
    ordered = sorted(plans, key=lambda plan: (-plan.warp_ends, plan.piece_id))
    return ordered[:limit]
