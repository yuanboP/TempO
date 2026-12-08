"""Reports assembled from a set of specimens."""

from . import catalog, hardware, readings


def coverage_report(profile_name, samples):
    """Count and mean corrected value per material."""
    profile = catalog.profile(profile_name)
    bench = hardware.bench_for(profile)
    buckets = {}
    for sample in samples:
        buckets.setdefault(sample.material, []).append(
            readings.corrected_on(bench, sample)
        )
    return {
        material: (len(values), round(sum(values) / len(values), 6))
        for material, values in sorted(buckets.items())
    }


def material_leaders(profile_name, samples):
    """Ident holding the highest corrected value in each material bucket."""
    profile = catalog.profile(profile_name)
    bench = hardware.bench_for(profile)
    best = {}
    for sample in samples:
        value = readings.corrected_on(bench, sample)
        current = best.get(sample.material)
        if current is None or value > current[1]:
            best[sample.material] = (sample.ident, value)
    return {material: ident for material, (ident, _) in sorted(best.items())}
