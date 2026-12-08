"""Public loft operations that walk a lay spec."""

from __future__ import annotations

from typing import Any

from . import lay
from .book import LayBook
from .coils import Coil
from .specs import LaySpec, StruckCoil


def preview_lay(spec: LaySpec) -> dict[str, Any]:
    plan = lay.compile_lay(spec)
    return {
        "strands": plan.strand_count,
        "pitch": plan.helix_pitch,
        "radius": plan.radius_mm,
        "mark": plan.lay_mark,
        "garnish": dict(plan.garnish_map),
        "knots": len(plan.tension_knots),
    }


def ticket_lay(spec: LaySpec) -> str:
    plan = lay.compile_lay(spec)
    bits = [
        f"{plan.strand_count}{plan.twist_dir}",
        f"pitch {plan.helix_pitch:.3f}",
        f"mark {plan.lay_mark}",
    ]
    if plan.garnish_map:
        bits.append("garnish " + ",".join(sorted(plan.garnish_map)))
    return " / ".join(bits)


def register_lay(spec: LaySpec, book: LayBook) -> LayBook:
    plan = lay.compile_lay(spec)
    book.record(spec, plan)
    return book


def run_walk(spec: LaySpec, coil: Coil) -> StruckCoil:
    bound = spec.for_coil(coil)
    plan = lay.compile_lay(bound)
    return lay.strike(plan, coil)
