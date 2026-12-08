"""Turning raw sample readings into banded results."""

from . import bands
from . import curves


def grade_with(sample, compiled, dilution=1.0):
    """Grade one sample against already compiled curves."""
    values = {}
    placed = {}
    for analyte, signal in sorted(sample["readings"].items()):
        curve = compiled.get(analyte)
        if curve is None:
            continue
        value = round(curve.concentration(signal) * dilution, 6)
        values[analyte] = value
        placed[analyte] = bands.band_for(analyte, value)
    return {
        "sample_id": sample["sample_id"],
        "matrix": sample["matrix"],
        "dilution": dilution,
        "values": values,
        "bands": placed,
    }


def grade_sample(sample, bench_id, dilution=1.0):
    """Grade one sample on a bench."""
    return grade_with(sample, curves.compile_curves(bench_id), dilution)


def grade_run(samples, bench_id, dilution=1.0):
    """Grade a whole run on a bench."""
    compiled = curves.compile_curves(bench_id)
    return [grade_with(sample, compiled, dilution) for sample in samples]


def off_band(graded):
    """Analytes in a graded result that are not in the normal band."""
    return sorted(a for a, band in graded["bands"].items() if band not in ("normal", bands.UNBANDED))
