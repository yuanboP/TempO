"""One-off lookups used by the pressroom console."""

from .plates import build_plate_set


def plate_set_for(job):
    """Plate set for the pairing this job is booked on."""
    return build_plate_set(job.press, job.stock)


def describe_job(job):
    """Console summary line data for a booked job."""
    plates = plate_set_for(job)
    return {
        "job": job.name,
        "pairing": plates.describe(),
        "units": list(plates.units),
        "forms": len(job.forms),
        "limits": dict(plates.coverage_limit),
    }


def unit_limit(job, unit):
    """Coverage limit the console shows for one ink unit."""
    return plate_set_for(job).coverage_limit[unit]
