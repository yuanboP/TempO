"""Splices are checked against one standing spec."""

from __future__ import annotations

from ropewalk.coil import Coil
from ropewalk.lay import LaySpec


def both_match(spec: LaySpec, coil_a: Coil, coil_b: Coil) -> bool:
    """True when both coils are accepted by the same standing spec."""
    matcher = spec.matcher
    return matcher.accepts(coil_a.sequence) and matcher.accepts(coil_b.sequence)
