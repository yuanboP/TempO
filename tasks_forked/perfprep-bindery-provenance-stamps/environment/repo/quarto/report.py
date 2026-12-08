"""Human readable reports about a bound volume."""

from .press import Press
from .registry import gathering_ids
from .seal import short_seal


def binding_report(volume):
    """A line per gathering describing how the volume was bound."""
    press = Press(volume)
    lines = ["volume: %s" % volume.title]
    for gathering_id in gathering_ids(volume):
        gathering = volume.gathering(gathering_id)
        lines.append(
            "  %s  leaves=%d sheets=%d seal=%s"
            % (
                gathering_id,
                len(gathering.leaves),
                gathering.sheet_count(),
                short_seal(press.seal(gathering_id)),
            )
        )
    return "\n".join(lines)
