"""Band lookups for hive rosters."""


def band_index(survey, hives):
    """Map ``hive_id`` -> band code for a roster of hives."""
    roster = list(hives)
    codes = survey.sweep([(h.easting, h.northing) for h in roster])
    return dict(zip((h.hive_id for h in roster), codes))


def band_of(survey, hive):
    """Band code for one hive."""
    return band_index(survey, [hive])[hive.hive_id]


def group_ids_by_band(index):
    """Invert a band index into ``band`` -> sorted list of hive ids."""
    out = {}
    for hive_id, band in index.items():
        out.setdefault(band, []).append(hive_id)
    for ids in out.values():
        ids.sort()
    return out
