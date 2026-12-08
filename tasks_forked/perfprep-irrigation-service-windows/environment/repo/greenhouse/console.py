# Operator console: single-valve pokes, outside any reconcile cycle.


def inspect(registry, valve_id):
    return registry.descriptor(valve_id).summary()


def members(registry, manifold):
    return registry.manifold_members(manifold)
