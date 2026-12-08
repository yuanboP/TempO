"""Read-only summaries the warden pins up at the end of a session."""

from collections import Counter

from .schemes import common_name


def species_tally(station, references):
    """Count the species behind *references* as the registry holds them."""
    tally = Counter()
    for reference in references:
        record = station.retrieve(reference)
        if record is not None:
            tally[record["species"]] += 1
    return dict(tally)


def readable_tally(tally):
    """Turn a species-code tally into vernacular names, biggest first."""
    pairs = [(common_name(code), count) for code, count in tally.items()]
    pairs.sort(key=lambda pair: (-pair[1], pair[0]))
    return pairs


def rejection_digest(report):
    """Group an intake report's rejections by reason."""
    digest = {}
    for ring, reason in report.rejected:
        digest.setdefault(reason, []).append(ring)
    return digest


def session_line(station, report):
    """One line for the station diary."""
    return "%s: %d lodged, %d rejected (warden %s)" % (
        station.code, len(report.receipts), len(report.rejected),
        station.warden)
