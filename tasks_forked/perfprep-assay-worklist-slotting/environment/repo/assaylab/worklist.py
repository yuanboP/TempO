"""Turning an accepted sample set into work for the bench."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Loading:
    """One instrument holding one priority band's worth of samples."""

    instrument: str
    priority: int
    sample_ids: tuple
    dwell_ms: int


def buckets(samples):
    """Split samples into ``(instrument, priority, members)`` in run order.

    Instruments keep the order they are first seen in.  Inside an instrument
    the higher priority band runs first, and inside a band the samples are in
    ``sample_id`` order.
    """
    seen = []
    grouped = {}
    for sample in samples:
        if sample.instrument not in grouped:
            grouped[sample.instrument] = {}
            seen.append(sample.instrument)
        grouped[sample.instrument].setdefault(sample.priority, []).append(sample)
    ordered = []
    for instrument in seen:
        bands = grouped[instrument]
        for priority in sorted(bands, reverse=True):
            members = sorted(bands[priority], key=lambda item: item.sample_id)
            ordered.append((instrument, priority, members))
    return ordered


def loadings(bench, samples):
    """Describe each bucket as it will sit on its instrument."""
    described = []
    for instrument, priority, members in buckets(samples):
        profile = bench.link_for(instrument).profile
        described.append(
            Loading(
                instrument=instrument,
                priority=priority,
                sample_ids=tuple(member.sample_id for member in members),
                dwell_ms=profile.dwell_ms * len(members),
            )
        )
    return described


def sample_ids(entries):
    """Flatten any sequence of loading-like records back to plain ids."""
    flat = []
    for entry in entries:
        flat.extend(entry.sample_ids)
    return flat
