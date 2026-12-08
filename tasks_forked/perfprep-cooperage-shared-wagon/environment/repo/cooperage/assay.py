"""Croze-cut assay taken from a stave lot's ticket fields."""


def assay_croze(lot):
    """Return the croze-cut key a jointer would cut for this lot."""
    species = "".join(ch.lower() for ch in lot.species if ch.isalpha())
    moisture_band = int(round(lot.moisture * 2.0))
    kerf_band = int(round(lot.thickness_mm * 1.5 + lot.kiln_hours * 0.25))
    rive = "R" if lot.rived else "S"
    return "{species}:{moisture_band}:{kerf_band}:{rive}".format(
        species=species,
        moisture_band=moisture_band,
        kerf_band=kerf_band,
        rive=rive,
    )


def same_croze(left, right):
    """True when two lots take the same croze cut."""
    return assay_croze(left) == assay_croze(right)
