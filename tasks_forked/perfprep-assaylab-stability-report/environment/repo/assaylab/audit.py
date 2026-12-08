"""Re-taking specimens that an earlier pass marked as suspect."""

from . import catalog, hardware, readings


def recheck_flagged(profile_name, samples, flagged):
    """Corrected values for the flagged idents only."""
    profile = catalog.profile(profile_name)
    bench = hardware.bench_for(profile)
    wanted = set(flagged)
    out = {}
    for sample in samples:
        if sample.ident in wanted:
            out[sample.ident] = readings.corrected_on(bench, sample)
    return out


def settled(profile_name, samples, flagged, tolerance=0.05):
    """Flagged idents that now sit inside *tolerance* of their nominal."""
    rechecked = recheck_flagged(profile_name, samples, flagged)
    by_ident = {sample.ident: sample for sample in samples}
    return sorted(
        ident
        for ident, value in rechecked.items()
        if readings.deviation(by_ident[ident], value) <= tolerance
    )
