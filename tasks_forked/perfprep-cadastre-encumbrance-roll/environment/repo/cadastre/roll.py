"""Rolls: tabular views of a survey once the register has been consulted."""


def build_holder_roll(registry, survey):
    """One line per standing parcel: who holds it."""
    standing = survey.standing()
    parcels = registry.resolve_many([entry.code for entry in standing])
    lines = []
    for entry in standing:
        parcel = parcels[entry.code]
        if parcel["status"] == "vacated":
            continue
        lines.append({"code": entry.code, "holder": parcel["holder"]})
    lines.sort(key=lambda line: (line["holder"], line["code"]))
    return lines


def build_band_roll(registry, survey):
    """Total standing area per zoning band."""
    standing = survey.standing()
    parcels = registry.resolve_many([entry.code for entry in standing])
    totals = {}
    for entry in standing:
        parcel = parcels[entry.code]
        if parcel["status"] == "vacated":
            continue
        totals[parcel["band"]] = totals.get(parcel["band"], 0) + parcel["area_sqm"]
    return [
        {"band": band, "area_sqm": totals[band]}
        for band in sorted(totals)
    ]


def build_vacancy_roll(registry, survey):
    """The standing parcels the register reports as vacated."""
    standing = survey.standing()
    parcels = registry.resolve_many([entry.code for entry in standing])
    return sorted(
        entry.code for entry in standing if parcels[entry.code]["status"] == "vacated"
    )
