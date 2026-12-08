"""Goods-in checks, run before an assembly is ever hooked."""

from .crates import duplicate_tags, walk
from .rollup import net_mass, subtree_mass

MAX_INTAKE_KG = 12000.0
MAX_CRATE_KG = 3000.0


class IntakeError(ValueError):
    """Raised when an assembly may not be accepted onto the pad."""


def check_intake(crate):
    """Accept a loose assembly onto the pad and return its gross mass."""
    dupes = duplicate_tags(crate)
    if dupes:
        raise IntakeError("repeated stencil: %s" % ", ".join(dupes))
    gross = subtree_mass(crate)
    if gross > MAX_INTAKE_KG:
        raise IntakeError("assembly %s is %.1f kg, pad takes %.1f kg"
                          % (crate.tag, gross, MAX_INTAKE_KG))
    return gross


def overweight_crates(root):
    """Tags of crates whose own contents exceed the single-crate limit."""
    return [c.tag for c in walk(root) if net_mass(c) > MAX_CRATE_KG]
