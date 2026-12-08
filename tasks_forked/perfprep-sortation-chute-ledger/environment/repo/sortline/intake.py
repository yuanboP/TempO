"The arrivals desk: one parcel at a time, before a wave is formed."

from . import routing


class Rejected(Exception):
    "Raised when a parcel cannot be placed by the current chain."


def accept(parcel, chain):
    "Place a single arriving parcel, or reject it."
    chute = routing.chute_of(parcel, chain)
    if chute == chain.fallback:
        raise Rejected("no rule matches %s" % parcel.route_tag)
    if parcel.oversize and parcel.weight_g > 30000:
        raise Rejected("%s exceeds the oversize belt limit" % parcel.parcel_id)
    return chute


def accept_all(parcels, chain):
    "Place a trickle of arrivals, returning placements and rejections."
    placed = []
    rejected = []
    for parcel in parcels:
        try:
            placed.append((parcel.parcel_id, accept(parcel, chain)))
        except Rejected as exc:
            rejected.append((parcel.parcel_id, str(exc)))
    return placed, rejected
