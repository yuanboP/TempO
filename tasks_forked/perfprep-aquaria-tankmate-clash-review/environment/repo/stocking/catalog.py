"""Read-only lookups over the species table."""

from . import taxonomy, traits


def describe_species(species_id):
    """A one-species summary, keyed by any accepted spelling."""
    canonical = taxonomy.canonical_id(species_id)
    rec = taxonomy.record(canonical)
    return {
        "species_id": canonical,
        "common_name": rec.common_name,
        "adult_cm": rec.adult_cm,
        "min_group": rec.min_group,
        "temp_c": (rec.temp_lo, rec.temp_hi),
        "traits": tuple(sorted(traits.signature_for(canonical))),
    }


def search_by_trait(trait):
    """Every canonical species id whose signature carries ``trait``."""
    table = traits.signature_map(sorted(taxonomy.SPECIES))
    return table.carrying(trait)


def temperature_overlap(species_ids):
    """Shared temperature window, or None if the ids do not overlap."""
    lo, hi = -100.0, 100.0
    for species_id in species_ids:
        rec = taxonomy.record(taxonomy.canonical_id(species_id))
        lo = max(lo, rec.temp_lo)
        hi = min(hi, rec.temp_hi)
    return (lo, hi) if lo <= hi else None
