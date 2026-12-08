"""Assessment front end.

Every consumer in the package goes through :meth:`Engine.program_for`; the
engine owns the programs it has built so far.
"""

from . import grammar
from .registry import Registry


class Engine(object):
    def __init__(self, registry=None):
        self.registry = registry if registry is not None else Registry.builtin()
        self._programs = {}

    def _acquire(self, key, source):
        program = self._programs.get(key)
        if program is None:
            program = grammar.compile_source(source)
            self._programs[key] = program
        return program

    def program_for(self, name):
        return self._acquire(name, self.registry.source_for(name))

    def assess(self, name, shipment):
        return self.program_for(name).apply(shipment)

    def assess_all(self, name, shipments):
        program = self.program_for(name)
        return [program.apply(shipment) for shipment in shipments]

    def fields_used(self, name):
        return self.program_for(name).fields()

    def rate_card(self, name, samples):
        program = self.program_for(name)
        return {
            sample.get("origin", "?"): program.apply(sample).rate
            for sample in samples
        }

    def known(self):
        return self.registry.names()

    def forget(self, key=None):
        if key is None:
            self._programs.clear()
        else:
            self._programs.pop(key, None)

    def resident(self):
        return sorted(self._programs)
