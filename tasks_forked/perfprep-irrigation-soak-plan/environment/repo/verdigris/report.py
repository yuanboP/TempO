"""Human-readable summaries."""

from . import topology


def manifold_summary(manifold):
    """Per-zone emitter counts and delivery totals."""
    lookup = topology.build_lookup(manifold)
    buckets = {}
    for record in topology.distinct(lookup):
        bucket = buckets.setdefault(
            record.emitter.zone, {"zone": record.emitter.zone, "emitters": 0, "lpm": 0.0}
        )
        bucket["emitters"] += 1
        bucket["lpm"] = round(bucket["lpm"] + record.effective_lpm, 4)
    return [buckets[zone] for zone in sorted(buckets)]


def weakest_emitters(manifold, count=3):
    """The `count` emitters delivering least, weakest first."""
    lookup = topology.build_lookup(manifold)
    ranked = sorted(topology.distinct(lookup), key=lambda r: (r.effective_lpm, r.emitter.tag))
    return [r.emitter.tag for r in ranked[:count]]
