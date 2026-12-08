"""Turn a cordage spec into a closed-lay mill program."""

from __future__ import annotations

from dataclasses import dataclass
from math import pi, sqrt

from hawser.specs import Coil, CordSpec, DENSITY, FiberMismatch, PACKING


@dataclass(frozen=True)
class LayProgram:
    spec: CordSpec
    ply_schedule: tuple
    helix_table: tuple
    tension_n: float
    bobbin_rpm: float
    soak_minutes: float
    rated_break_kg: float
    nominal_kg_per_m: float
    traverse_mm: float
    flyer_ratio: float


def _helix_table(spec: CordSpec) -> tuple:
    rows = []
    steps = 180
    radius = spec.diameter_mm * 0.5
    lead = 1000.0 / spec.twist_tpm
    for k in range(steps):
        ang = (k / steps) * (2.0 * pi)
        ds = sqrt(radius * radius + lead * lead)
        r_k = radius * (1.0 + 0.002 * (k % 7))
        rows.append((ang, ds, r_k))
    return tuple(rows)


def _ply_schedule(spec: CordSpec) -> tuple:
    helix = sqrt(1.0 + (spec.twist_tpm * spec.diameter_mm * 0.001) ** 2)
    rows = []
    for i in range(spec.strand_count):
        phase = (i / spec.strand_count) * (2.0 * pi)
        tpm = spec.twist_tpm * helix * (1.0 + 0.02 * (i % 3))
        share = spec.target_break_kg * 9.81 / spec.strand_count
        tension = share * PACKING[spec.fiber]
        rows.append((i, tpm, tension, phase))
    return tuple(rows)


def schedule_lay(spec: CordSpec) -> LayProgram:
    packing = PACKING[spec.fiber]
    density = DENSITY[spec.fiber]
    ply = _ply_schedule(spec)
    helix = _helix_table(spec)
    area_mm2 = pi * (spec.diameter_mm * 0.5) ** 2 * packing
    # mm^2 * g/cm^3 -> g/m via 0.1, then kilograms.
    nominal_kg_per_m = (area_mm2 * density * 0.1) / 1000.0
    soak = 0.0
    rated = spec.target_break_kg * packing
    if spec.tarred:
        nominal_kg_per_m *= 1.12
        soak = 12.0
        rated *= 0.92
    flyer = spec.twist_tpm * spec.diameter_mm / 100.0
    traverse = spec.diameter_mm * 2.4
    rpm = 1800.0 / max(spec.diameter_mm, 1.0)
    tension_n = sum(row[2] for row in ply)
    return LayProgram(
        spec=spec,
        ply_schedule=ply,
        helix_table=helix,
        tension_n=tension_n,
        bobbin_rpm=rpm,
        soak_minutes=soak,
        rated_break_kg=rated,
        nominal_kg_per_m=nominal_kg_per_m,
        traverse_mm=traverse,
        flyer_ratio=flyer,
    )


def apply_program(program: LayProgram, coil: Coil) -> dict:
    if coil.fiber != program.spec.fiber:
        raise FiberMismatch(
            f"coil {coil.tag} is {coil.fiber}, job is {program.spec.fiber}"
        )
    nominal_mass = program.nominal_kg_per_m * coil.length_m
    fill = coil.mass_kg / nominal_mass
    return {
        "tag": coil.tag,
        "length_m": coil.length_m,
        "diameter_mm": program.spec.diameter_mm,
        "lay": program.spec.lay,
        "break_load_kg": program.rated_break_kg * fill,
    }


def evaluate(spec: CordSpec, coil: Coil) -> dict:
    return apply_program(schedule_lay(spec), coil)
