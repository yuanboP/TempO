"""Panel-level runs: a tray, a lot comparison, a dilution series."""

from .samples import Sample


def run_panel(bench, samples):
    """Read every sample on the tray."""
    return [bench.measure(sample) for sample in samples]


def panel_summary(readings):
    if not readings:
        return {"count": 0, "mean": 0.0, "peak": 0.0}
    values = [reading.value for reading in readings]
    return {
        "count": len(values),
        "mean": sum(values) / len(values),
        "peak": max(values),
    }


def compare_lots(bench, lots):
    """Summarise each lot of samples, keyed by lot name."""
    out = {}
    for lot in sorted(lots):
        out[lot] = panel_summary(run_panel(bench, lots[lot]))
    return out


def replicate_series(bench, sample, dilutions):
    """Re-read one sample across a dilution series."""
    return [
        bench.measure(Sample(sample.code, sample.family, sample.signal, dilution))
        for dilution in dilutions
    ]


def families_touched(bench):
    return bench.families()
