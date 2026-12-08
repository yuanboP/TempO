"""Bioload arithmetic."""

from . import model, taxonomy, traits


def _units_for(signature, rec, count):
    load = (rec.adult_cm ** 1.4) * count
    if "boisterous" in signature:
        load *= 1.30
    if "substrate-dweller" in signature:
        load *= 0.85
    if "invertebrate" in signature:
        load *= 0.15
    return load


def bioload_units(plan):
    """Total waste units the plan would produce at adult size."""
    ids = [taxonomy.canonical_id(e.species_id) for e in plan.entries]
    table = traits.signature_map(sorted(set(ids)))
    total = 0.0
    for entry, species_id in zip(plan.entries, ids):
        total += _units_for(table.of(species_id), taxonomy.record(species_id), entry.count)
    return round(total, 2)


def capacity_units(plan):
    return round(plan.litres * 1.6, 2)


def bioload_findings(plan):
    used = bioload_units(plan)
    cap = capacity_units(plan)
    if used <= cap:
        return []
    return [model.Finding("bioload", plan.name, "%.2f of %.2f units" % (used, cap))]
