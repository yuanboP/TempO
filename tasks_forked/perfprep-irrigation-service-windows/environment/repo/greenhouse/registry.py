# Valve registry: the bench's handle on the manifold bus.

from . import lookup
from . import transport
from .descriptors import ValveDescriptor


class ValveRegistry:
    def __init__(self, endpoint, calendar):
        self._endpoint = endpoint
        self._calendar = calendar

    @property
    def calendar(self):
        return self._calendar

    def catalogue(self):
        return {row["valve_id"]: row for row in transport.pull_manifest(self._endpoint)}

    def descriptor(self, valve_id):
        return ValveDescriptor(lookup.row_for(self._endpoint, valve_id), self._calendar)

    def manifold_members(self, manifold):
        return lookup.addresses_on(self._endpoint, manifold)
