"""How many pulses a segment needs to stay inside the pump ceiling."""

import math


def stages_for(node, draws, capacity):
    """Pulse count for `node`'s subtree given a per-pulse `capacity`."""
    if capacity <= 0:
        raise ValueError("capacity must be positive")
    total = draws[node.key]
    if total <= capacity:
        return 1
    return int(math.ceil(total / capacity))


def is_staged(node, draws, capacity):
    return stages_for(node, draws, capacity) > 1


def headroom(node, draws, capacity):
    """Spare litres per minute across the pulses allotted to `node`."""
    stages = stages_for(node, draws, capacity)
    return capacity * stages - draws[node.key]
