"""Compose a walk plan from a lay spec and strike coils against it."""

from __future__ import annotations

import hashlib
import math

from .coils import Coil
from .specs import LaySpec, StruckCoil, WalkPlan

_TENSION_SAMPLES = 32


def compile_lay(spec: LaySpec) -> WalkPlan:
    plan = getattr(spec, "_plan", None)
    if plan is not None:
        return plan
    plan = _compose_plan(spec)
    spec._plan = plan
    return plan


def strike(plan: WalkPlan, coil: Coil) -> StruckCoil:
    length = coil.length_m
    turns = length * 1000.0 / plan.helix_pitch
    mean = sum(plan.tension_knots) / len(plan.tension_knots)
    mean *= 1.0 + 0.002 * length
    extras = {}
    if plan.garnish_map:
        extras["garnish"] = dict(plan.garnish_map)
    extras["radius_mm"] = plan.radius_mm
    extras["twist_dir"] = plan.twist_dir
    return StruckCoil(
        tag=coil.tag,
        length_m=length,
        turns=round(turns, 6),
        mean_tension=round(mean, 6),
        lay_mark=plan.lay_mark,
        extras=extras,
    )


def _compose_plan(spec: LaySpec) -> WalkPlan:
    diameter = spec.yarn.diameter_mm
    strands = spec.strands
    radius = diameter / (2.0 * math.sin(math.pi / strands))
    pitch = 1000.0 / spec.twist_per_metre
    knots: list[float] = []
    phase = strands * (1 if spec.twist_dir == "Z" else -1)
    for index in range(_TENSION_SAMPLES):
        t = index / (_TENSION_SAMPLES - 1)
        crown = 1.0 + 0.15 * math.sin(2.0 * math.pi * t + phase)
        pack = 1.0 + radius / 120.0
        fibre = spec.yarn.twist_multiplier
        density = 1.0 + spec.yarn.linear_density / 400.0
        knots.append(round(fibre * crown * pack * density, 6))
    garnish_map: dict[str, float] = {}
    for item in spec.garnish:
        garnish_map[item.kind] = round((item.station + radius / 1000.0) % 1.0, 6)
    mark = _lay_mark(spec, radius, pitch, knots)
    return WalkPlan(
        helix_pitch=pitch,
        radius_mm=round(radius, 6),
        strand_count=strands,
        twist_dir=spec.twist_dir,
        tension_knots=tuple(knots),
        garnish_map=garnish_map,
        lay_mark=mark,
        bound_length=spec.bound_length,
    )


def _lay_mark(
    spec: LaySpec, radius: float, pitch: float, knots: list[float]
) -> str:
    blob = "|".join(
        [
            spec.yarn.name,
            spec.twist_dir,
            str(spec.strands),
            f"{spec.twist_per_metre:.4f}",
            f"{radius:.4f}",
            f"{pitch:.4f}",
            ",".join(f"{k:.4f}" for k in knots[::4]),
            ",".join(sorted(g.kind for g in spec.garnish)),
        ]
    )
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:10]
