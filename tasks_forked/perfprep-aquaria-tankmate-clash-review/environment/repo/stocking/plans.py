"""Plan review."""

from . import model, taxonomy, traits, volume


def _group_findings(plan):
    ids = [taxonomy.canonical_id(e.species_id) for e in plan.entries]
    table = traits.signature_map(sorted(set(ids)))
    out = []
    for entry, species_id in zip(plan.entries, ids):
        if "shoaling" not in table.of(species_id):
            continue
        rec = taxonomy.record(species_id)
        if entry.count < rec.min_group:
            out.append(model.Finding(
                "group-size", species_id, "%d of %d" % (entry.count, rec.min_group)))
    return out


def _floor_findings(plan):
    ids = [taxonomy.canonical_id(e.species_id) for e in plan.entries]
    table = traits.signature_map(sorted(set(ids)))
    used = 0.0
    for entry, species_id in zip(plan.entries, ids):
        if "substrate-dweller" not in table.of(species_id):
            continue
        used += entry.count * taxonomy.record(species_id).adult_cm * 6.0
    if used <= plan.floor_cm2:
        return []
    return [model.Finding(
        "floor-space", plan.name, "%.0f of %.0f cm2" % (used, plan.floor_cm2))]


def _temperature_findings(plan):
    ids = [taxonomy.canonical_id(e.species_id) for e in plan.entries]
    lo, hi = -100.0, 100.0
    for species_id in ids:
        rec = taxonomy.record(species_id)
        lo = max(lo, rec.temp_lo)
        hi = min(hi, rec.temp_hi)
    if lo <= hi:
        return []
    return [model.Finding("temp-band", plan.name, "no shared window")]


_CHECKS = (_group_findings, _floor_findings, _temperature_findings, volume.bioload_findings)


def review_plan(plan):
    """Review a plan and return every finding it raises."""
    findings = []
    for check in _CHECKS:
        findings.extend(check(plan))
    return model.Review(plan.name, tuple(sorted(set(findings))))


def preview_addition(plan, species_id):
    """What a candidate species would bring to, and share with, a plan."""
    candidate = traits.signature_for(species_id)
    shared = set()
    for entry in plan.entries:
        shared |= candidate & traits.signature_for(entry.species_id)
    return model.Preview(taxonomy.canonical_id(species_id), candidate, frozenset(shared))
