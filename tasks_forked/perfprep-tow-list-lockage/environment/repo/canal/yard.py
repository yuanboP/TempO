"""The flight as the keeper works it: specs plus any chamber currently held."""

from canal import chamber as chamber_mod


class LockYard:
    def __init__(self, specs):
        self._specs = {spec.chamber_id: spec for spec in specs}
        self._held = {}

    def lookup(self, chamber_id):
        return self._specs.get(chamber_id)

    def chambers(self):
        return list(self._specs.values())

    def held(self, chamber_id):
        return self._held.get(chamber_id)

    def retain(self, chamber_id):
        current = self._held.get(chamber_id)
        if current is not None and not current.drained:
            return current
        opened = chamber_mod.flood_chamber(self, chamber_id)
        self._held[chamber_id] = opened
        return opened

    def release(self, chamber):
        self._held.pop(chamber.chamber_id, None)
        chamber.drain()
