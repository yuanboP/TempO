"""Hydraulic maths for a manifold."""

GRAVITY_KPA_PER_M = 9.81
SHARE_PENALTY = 0.25


def compensation_curve(manifold):
    """Delivery factor per emitter tag at the manifold inlet pressure."""
    head = float(manifold.inlet_kpa)
    if head <= 0.0:
        raise ValueError("manifold %s has no inlet pressure" % manifold.name)
    total = sum(e.nominal_lpm for e in manifold.emitters) or 1.0
    curve = {}
    for emitter in manifold.emitters:
        drop = emitter.elevation_m * GRAVITY_KPA_PER_M
        share = emitter.nominal_lpm / total
        factor = (head - drop) / head * (1.0 - SHARE_PENALTY * share)
        curve[emitter.tag] = round(max(factor, 0.05), 6)
    return curve


def litres(effective_lpm, minutes):
    """Water delivered by an emitter running for `minutes`."""
    return round(effective_lpm * minutes, 3)
