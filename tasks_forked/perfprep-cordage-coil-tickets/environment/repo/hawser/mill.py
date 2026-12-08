"""Closing-floor operations that consume a lay job."""

from __future__ import annotations

from hawser import lay
from hawser.creel import Creel
from hawser.job import LayJob
from hawser.specs import Coil
from hawser.vat import TarVat


def charge_bobbins(job: LayJob, creel: Creel) -> list[dict]:
    if job._program is None:
        job._program = lay.schedule_lay(job.spec)
    program = job._program
    needed = job.spec.strand_count
    if creel.stations() < needed:
        raise ValueError(f"creel has {creel.stations()} stations, need {needed}")
    charged = []
    for index, ply in enumerate(program.ply_schedule):
        bobbin = creel.bobbins[index]
        if bobbin.yarn_tex != job.spec.yarn_tex:
            raise ValueError(
                f"station {bobbin.station} is {bobbin.yarn_tex} tex, "
                f"spec is {job.spec.yarn_tex}"
            )
        charged.append(
            {
                "station": bobbin.station,
                "tpm": ply[1],
                "tension_n": ply[2],
                "meters": bobbin.meters,
            }
        )
    return charged


def set_tensioners(job: LayJob) -> dict:
    if job._program is None:
        job._program = lay.schedule_lay(job.spec)
    program = job._program
    return {
        "bay": job.bay,
        "total_n": program.tension_n,
        "per_strand": [row[2] for row in program.ply_schedule],
    }


def soak_tar(job: LayJob, vat: TarVat) -> dict:
    if job._program is None:
        job._program = lay.schedule_lay(job.spec)
    program = job._program
    if program.soak_minutes > 0 and not vat.can_soak(program.soak_minutes):
        raise ValueError("vat is not ready for a tarred soak")
    return {
        "minutes": program.soak_minutes,
        "temp_c": vat.temp_c if program.soak_minutes else None,
    }


def closing_setpoints(job: LayJob) -> dict:
    if job._program is None:
        job._program = lay.schedule_lay(job.spec)
    program = job._program
    return {
        "flyer_ratio": program.flyer_ratio,
        "traverse_mm": program.traverse_mm,
        "bobbin_rpm": program.bobbin_rpm,
        "bay": job.bay,
        "shift": job.shift,
    }


def inspect_coil(job: LayJob, coil: Coil) -> dict:
    return lay.evaluate(job.spec, coil)
