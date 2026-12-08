"""Reports the store manager prints at the end of the day."""

from .envelope import envelope_for, band_of, RESOLUTION


def grade_mix(spec, lots):
    """Mass per resolved band label; unmatched grades land under ``None``."""
    envelope = envelope_for(spec)
    mix = {}
    for lot in lots:
        label = band_of(envelope, lot.screen_grade)
        mix[label] = mix.get(label, 0.0) + lot.mass_kg
    return mix


def coverage_ratio(spec):
    """Fraction of the resolved span that any band actually claims."""
    envelope = envelope_for(spec)
    if not envelope.grid:
        return 0.0
    claimed = sum(1 for cell in envelope.grid if cell is not None)
    return claimed / float(RESOLUTION)


def dry_mix(spec, lots):
    envelope = envelope_for(spec)
    mix = {}
    for lot in lots:
        label = band_of(envelope, lot.screen_grade)
        mix[label] = mix.get(label, 0.0) + lot.dry_mass_kg()
    return mix


def format_mix(mix):
    rows = []
    for label in sorted(mix, key=lambda k: (k is None, k)):
        rows.append("%-10s %10.1f" % (label if label else "unmatched", mix[label]))
    return "\n".join(rows)
