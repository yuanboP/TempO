"""The paper that goes up to the cab."""

from dataclasses import dataclass

from .crates import walk
from .rollup import Rollup, subtree_mass
from .slings import sling_for


@dataclass
class Context:
    """Everything a manifest row is allowed to look at."""

    rollup: Rollup
    root: object
    capacity_kg: float


def _row(crate, ctx):
    entry = ctx.rollup.entry(crate.tag)
    return {
        "tag": crate.tag,
        "parent": entry.parent,
        "depth": entry.depth,
        "net_kg": round(entry.net_kg, 2),
        "sling": sling_for(ctx.rollup, crate.tag),
    }


def render_manifest(plan):
    """One row per crate in ``plan``, outermost crate first."""
    ctx = Context(plan.rollup, plan.root, plan.rig_capacity_kg)
    return [_row(crate, ctx) for crate in walk(plan.root)]


def manifest_lines(plan):
    """The manifest formatted for the clipboard in the cab."""
    lines = []
    for row in render_manifest(plan):
        lines.append("%s%-12s %8.2f kg  %s"
                     % ("  " * row["depth"], row["tag"], row["net_kg"], row["sling"]))
    return lines


def crate_card(crate):
    """A summary for a loose crate that has not been booked onto a plan."""
    return {
        "tag": crate.tag,
        "gross_kg": round(subtree_mass(crate), 2),
        "nested": len(crate.nested),
    }
