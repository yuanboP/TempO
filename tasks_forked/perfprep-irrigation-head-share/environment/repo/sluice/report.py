"""Rendering of a plan as the sheet handed to the ditch riders."""

from __future__ import annotations

from . import topology


def render_header(district):
    """The banner line at the top of a sheet."""
    network = topology.resolve_network(district)
    return "%s: %d channels off %s" % (
        district.name,
        len(network.sequence),
        district.head(),
    )


def render_sheet(district, plan):
    """One line per row: channel, volume and the route it follows."""
    lines = []
    for row in plan.rows:
        route = ">".join(row.route)
        lines.append("%s %d via %s" % (row.channel, row.volume, route))
    return lines


def render_shortfall(district, plan):
    """Lines for the rows that cannot be filled as written."""
    network = topology.resolve_network(district)
    lines = []
    for row in plan.rows:
        cap = topology.deliverable(network, row.channel)
        if row.volume > cap:
            lines.append("%s short by %d" % (row.channel, row.volume - cap))
    return lines
