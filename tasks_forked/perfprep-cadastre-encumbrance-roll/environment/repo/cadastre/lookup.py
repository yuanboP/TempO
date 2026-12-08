"""Counter-service lookups: one parcel, one enquiry."""


def describe_parcel(registry, code):
    """A one-line description of a single parcel, for the enquiry desk."""
    parcel = registry.resolve(code)
    return "%s / %s / %s / %d sqm" % (
        parcel["code"],
        parcel["holder"],
        parcel["band"],
        parcel["area_sqm"],
    )


def holder_of(registry, code):
    return registry.resolve(code)["holder"]
