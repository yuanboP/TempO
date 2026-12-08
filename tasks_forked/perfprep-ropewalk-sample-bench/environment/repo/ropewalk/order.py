"""Work orders bound to a standing lay."""

from __future__ import annotations

from ropewalk.coil import Coil
from ropewalk.lay import LaySpec


class WorkOrder:
    """A shop order that carries its own compiled lay spec."""

    def __init__(self, ref: str, diagram: str, fathoms: float = 1.0):
        if fathoms <= 0:
            raise ValueError("fathoms must be positive")
        self.ref = ref
        self.fathoms = float(fathoms)
        self.spec = LaySpec(ref, diagram)

    def inspect(self, coil: Coil) -> bool:
        return self.spec.matcher.accepts(coil.sequence)
