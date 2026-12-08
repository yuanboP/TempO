"""Reports assembled for the review desk."""

from .envelopes import canonical_method, envelope_key


def deposit_summary(lab, deposit_id, methods):
    """One line per method describing the band at the top of the deposit."""
    deposit = lab.deposit(deposit_id)
    top = deposit.depth_range()[0]
    lines = []
    for method in methods:
        key = envelope_key(deposit_id, method)
        envelope = lab.envelope(key)
        cutoff, tolerance = envelope.band(top)
        lines.append("%s %s %.3f +/- %.3f" % (deposit.name, envelope.method, cutoff, tolerance))
    return tuple(lines)


def method_table(lab, deposit_id, methods, depths):
    """Cutoff at each depth for each method."""
    table = {}
    for method in methods:
        key = envelope_key(deposit_id, method)
        envelope = lab.envelope(key)
        table[canonical_method(method)] = tuple(
            envelope.band(depth)[0] for depth in depths
        )
    return table
