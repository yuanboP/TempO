"""Expansion of a district's channel references into routing data."""

from __future__ import annotations


class Network:
    """Routing data for one district."""

    def __init__(self, district, chain, capacity, sequence):
        self.district = district
        self.chain = chain
        self.capacity = capacity
        self.sequence = sequence

    def route(self, channel_id):
        """The channels water crosses to reach *channel_id*, head first."""
        return self.chain[channel_id]


def resolve_network(district):
    """Expand every channel reference in *district* into routing data."""
    capacity = {}
    for cid in sorted(district.channels):
        capacity[cid] = district.channels[cid].capacity

    chain = {}
    for cid in sorted(district.channels):
        path = []
        seen = set()
        cursor = cid
        while cursor is not None:
            if cursor in seen:
                raise ValueError("channel %r loops back on itself" % cid)
            if cursor not in district.channels:
                raise KeyError("unknown channel %r referenced from %r" % (cursor, cid))
            seen.add(cursor)
            path.append(cursor)
            cursor = district.channels[cursor].parent
        path.reverse()
        chain[cid] = tuple(path)

    sequence = sorted(chain, key=lambda cid: (len(chain[cid]), cid))
    return Network(district, chain, capacity, sequence)


def head_share(network, channel_id):
    """Percentage of head-gate capacity that can reach *channel_id*."""
    path = network.chain[channel_id]
    throat = min(network.capacity[cid] for cid in path)
    return round(100 * throat / network.capacity[path[0]])


def deliverable(network, channel_id):
    """Acre-feet per turn that *channel_id* can actually take."""
    path = network.chain[channel_id]
    return min(network.capacity[cid] for cid in path)


def channel_head_share(district, channel_id):
    """Head share for a single channel of *district*."""
    return head_share(resolve_network(district), channel_id)


def channel_deliverable(district, channel_id):
    """Deliverable volume for a single channel of *district*."""
    return deliverable(resolve_network(district), channel_id)
