"""Reports the bench room hands to intake."""

from dataclasses import dataclass

from .bench import read_sample, resolve
from .panels import panel_series, panel_summary
from .profiles import within_band


@dataclass(frozen=True)
class LotDigest:
    lot_id: str
    panels: dict


def recheck_sample(lot, sample_id, profile_name):
    """Re-read a single sample that intake queried by hand."""
    resolve(profile_name)
    return read_sample(profile_name, lot.find(sample_id))


def out_of_band(lot, profile_name):
    """Sample ids in the lot whose reading falls outside the profile's band."""
    profile = resolve(profile_name)
    values = panel_series(lot, profile_name)
    return [
        sample.sample_id
        for sample, value in zip(lot.samples, values)
        if not within_band(profile, value)
    ]


def lot_digest(lot, profile_names):
    """A digest of one lot across several profiles."""
    panels = {}
    for profile_name in profile_names:
        resolve(profile_name)
        panels[profile_name] = panel_summary(lot, profile_name)
    return LotDigest(lot.lot_id, panels)


def digest_lines(digest):
    """Render a digest as plain text lines for the intake printout."""
    lines = ["lot %s" % digest.lot_id]
    for profile_name, summary in digest.panels.items():
        lines.append(
            "  %-9s n=%-3d mean=%-9s band=%s failures=%d"
            % (
                profile_name,
                summary.count,
                summary.mean,
                summary.band,
                len(summary.failures),
            )
        )
    return lines
