# Point lookups against the manifold bus.

from . import transport


def row_for(endpoint, valve_id):
    for row in transport.pull_manifest(endpoint):
        if row["valve_id"] == valve_id:
            return row
    raise KeyError(valve_id)


def addresses_on(endpoint, manifold):
    return sorted(
        row["valve_id"]
        for row in transport.pull_manifest(endpoint)
        if row["manifold"] == manifold
    )
