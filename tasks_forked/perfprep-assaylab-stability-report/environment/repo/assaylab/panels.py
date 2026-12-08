"""Panel runs: a fixed list of specimens taken against one profile."""

from . import catalog, hardware, readings


def run_panel(profile_name, samples):
    """Corrected values for every sample, in the order they were handed in."""
    profile = catalog.profile(profile_name)
    bench = hardware.bench_for(profile)
    return [(sample.ident, readings.corrected_on(bench, sample)) for sample in samples]


def panel_spread(profile_name, samples):
    """Difference between the highest and lowest corrected value in a panel."""
    values = [value for _, value in run_panel(profile_name, samples)]
    if not values:
        return 0.0
    return round(max(values) - min(values), 6)
