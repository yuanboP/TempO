"""Static parcel register.

Each parcel is a surveyed patch of forage with a centroid and the band it was
assigned to during the last aerial survey.  Bands are letter+digit codes.
"""

BAND_LETTERS = "ABCDEFGH"


def _register():
    rows = []
    for i in range(480):
        easting = (i * 337) % 4000
        northing = (i * 971) % 4000
        letter = BAND_LETTERS[(easting // 500) % 8]
        digit = (northing // 800) % 5
        rows.append((i, easting, northing, "%s%d" % (letter, digit)))
    return tuple(rows)


PARCELS = _register()


def band_codes():
    """Every band code present in the register, sorted."""
    return sorted({p[3] for p in PARCELS})
