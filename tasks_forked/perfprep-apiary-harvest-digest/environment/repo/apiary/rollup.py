"""Season rollups grouped by forage band."""

from .bands import band_index, band_of, group_ids_by_band
from .records import BandTreatment, BandYield


def yield_by_band(survey, hives, harvests):
    """Total harvested frames per band, sorted by band code."""
    roster = list(hives)
    index = band_index(survey, roster)
    counts = {}
    frames = {}
    for h in roster:
        band = index[h.hive_id]
        counts[band] = counts.get(band, 0) + 1
        frames.setdefault(band, 0)
    for rec in harvests:
        band = index.get(rec.hive_id)
        if band is None:
            continue
        frames[band] = frames.get(band, 0) + rec.frames
    return [BandYield(b, counts[b], frames.get(b, 0)) for b in sorted(counts)]


def treatment_by_band(survey, hives, treatments):
    """Distinct treatment agents applied per band, sorted by band code."""
    roster = list(hives)
    index = band_index(survey, roster)
    counts = {}
    agents = {}
    for h in roster:
        band = index[h.hive_id]
        counts[band] = counts.get(band, 0) + 1
        agents.setdefault(band, set())
    for rec in treatments:
        band = index.get(rec.hive_id)
        if band is None:
            continue
        agents[band].add(rec.agent_code)
    return [
        BandTreatment(b, counts[b], sorted(agents[b])) for b in sorted(counts)
    ]


def idle_bands(survey, hives, harvests):
    """Bands whose hives produced nothing all season."""
    index = band_index(survey, hives)
    grouped = group_ids_by_band(index)
    produced = {rec.hive_id for rec in harvests if rec.frames > 0}
    return sorted(b for b, ids in grouped.items() if not produced.intersection(ids))


def roster_note(survey, hive):
    """One-line placement note for a single hive."""
    return "%s in yard %s sits in band %s" % (
        hive.hive_id,
        hive.yard_id,
        band_of(survey, hive),
    )
