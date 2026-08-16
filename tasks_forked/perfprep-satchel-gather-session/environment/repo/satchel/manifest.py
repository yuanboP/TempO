
"""Building a manifest for a route."""


def build(courier, codes):
    """Every parcel on a route, fetched in one session."""
    with courier.gather() as session:
        for code in codes:
            session.want(code)
    return session.result


def weights(courier, codes):
    """The weight of each parcel on a route."""
    found = build(courier, codes)
    return {code: parcel.get("weight", 0) for code, parcel in found.items()}
