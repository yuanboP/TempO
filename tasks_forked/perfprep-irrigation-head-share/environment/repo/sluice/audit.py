"""Standing checks run against a district before a season opens."""

from __future__ import annotations

from . import topology


def unreachable(district):
    """Channels no water can get to."""
    network = topology.resolve_network(district)
    dead = []
    for cid in network.sequence:
        if topology.head_share(network, cid) == 0:
            dead.append(cid)
    return dead


def pinch_points(district, floor):
    """Channels whose head share has fallen under *floor* percent."""
    network = topology.resolve_network(district)
    tight = []
    for cid in network.sequence:
        if topology.head_share(network, cid) < floor:
            tight.append(cid)
    return tight


def gate_notice(district, channel_id):
    """The notice pinned to a single channel's headgate."""
    return "%s runs at %d%% of head" % (
        channel_id,
        topology.channel_head_share(district, channel_id),
    )
