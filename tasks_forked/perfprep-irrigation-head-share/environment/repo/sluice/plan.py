"""Turning delivery orders into a routed plan."""

from __future__ import annotations

from dataclasses import dataclass

from . import topology


@dataclass
class Row:
    """One order, pinned to the route it will follow."""

    channel: str
    volume: int
    route: tuple


@dataclass
class Plan:
    """The rows a district will run in a single turn."""

    district: str
    rows: list


def build_plan(district, orders):
    """Route every order and sort the turn from the head outwards."""
    network = topology.resolve_network(district)
    rows = []
    for order in orders:
        rows.append(Row(order.channel, order.volume, network.route(order.channel)))
    rows.sort(key=lambda row: (len(row.route), row.channel))
    return Plan(district.name, rows)


def overdrawn(district, orders):
    """Channels asked for more water than they can physically take."""
    network = topology.resolve_network(district)
    flagged = []
    for order in orders:
        if order.volume > topology.deliverable(network, order.channel):
            flagged.append(order.channel)
    return sorted(set(flagged))


def turn_volume(district, orders):
    """Total acre-feet the district would release for *orders*."""
    network = topology.resolve_network(district)
    total = 0
    for order in orders:
        total += min(order.volume, topology.deliverable(network, order.channel))
    return total
