"""Recipe matching and batch verification."""

from .benches import leased


def match_recipe(target, candidates, illuminant="D65"):
    """Return the (name, distance) of the candidate closest to *target*."""
    best = None
    with leased(illuminant) as bench:
        wanted = bench.lab(target)
        for name, reflectance in candidates:
            distance = bench.delta_e(wanted, bench.lab(reflectance))
            if best is None or distance < best[1]:
                best = (name, distance)
    return best


def verify_batch(standard, samples, tolerance, illuminant="D65"):
    """Return the ids of samples further than *tolerance* from *standard*."""
    rejects = []
    with leased(illuminant) as bench:
        reference = bench.lab(standard)
        for lot in samples:
            if bench.delta_e(reference, bench.lab(lot.reflectance)) > tolerance:
                rejects.append(lot.lot_id)
    return rejects


def spread(samples, illuminant="D65"):
    """Return the largest distance between any two of *samples*."""
    widest = 0.0
    with leased(illuminant) as bench:
        colours = [bench.lab(lot.reflectance) for lot in samples]
        for i, first in enumerate(colours):
            for second in colours[i + 1:]:
                widest = max(widest, bench.delta_e(first, second))
    return widest
