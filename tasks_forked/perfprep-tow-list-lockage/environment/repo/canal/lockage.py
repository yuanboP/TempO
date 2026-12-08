"""Movements the keeper already runs on the flight."""

from canal import chamber as chamber_mod


def pass_craft(yard, chamber_id, craft):
    """Put one craft through a chamber and drain behind it."""
    opened = chamber_mod.flood_chamber(yard, chamber_id)
    try:
        return opened.accept(craft)
    finally:
        opened.drain()


def pass_pair(yard, chamber_id, first, second):
    """Send two craft that share a rise through the same chamber."""
    opened = yard.retain(chamber_id)
    try:
        head = opened.accept(first)
        tail = opened.accept(second)
        return head, tail
    finally:
        yard.release(opened)


def breast_up(yard, chamber_id, craft):
    """Walk a craft in and hold its bow against the cill."""
    opened = yard.retain(chamber_id)
    try:
        ticket = opened.accept(craft)
        opened.hold_against_cill(craft)
        return ticket
    finally:
        yard.release(opened)


def shuttle_hopper(yard, chamber_id, hopper):
    """Pass an empty hopper and sweep the sill before dropping the gates."""
    opened = yard.retain(chamber_id)
    try:
        ticket = opened.accept(hopper)
        opened.clear_sill()
        return ticket
    finally:
        yard.release(opened)
