"""Reports produced for the vault curators."""

from . import shelves


def occupancy_table(plan, accessions):
    """Accession count per vault, vault names in sorted order."""
    counts = {}
    for accession in accessions:
        placement = plan.assign(accession)
        if placement is None:
            continue
        counts[placement.vault] = counts.get(placement.vault, 0) + 1
    return {vault: counts[vault] for vault in sorted(counts)}


def rule_usage(plan, accessions):
    """How many accessions each rule claimed, rules in policy order."""
    usage = {rule.label: 0 for rule in plan.ordered_rules()}
    for accession in accessions:
        placement = plan.assign(accession)
        if placement is not None and placement.rule in usage:
            usage[placement.rule] += 1
    return usage


def unplaced_listing(plan, accessions):
    """Accessions no rule claimed, in the order they were supplied."""
    return [a for a in accessions if plan.assign(a) is None]


def shelf_collisions(plan, accessions):
    """Vault/shelf pairs claimed by more than one accession."""
    seen = {}
    for accession in accessions:
        placement = plan.assign(accession)
        if placement is None:
            continue
        key = (placement.vault, placement.shelf)
        seen.setdefault(key, []).append(accession)
    return {
        "%s#%d" % key: sorted(members)
        for key, members in sorted(seen.items())
        if len(members) > 1
    }


def policy_summary(policy):
    """The rules of ``policy`` in the order they will be consulted."""
    plan = shelves.ShelfPlan.from_policy(policy)
    return {
        "policy": policy.name,
        "fallback_vault": policy.fallback_vault,
        "rules": [
            {"label": rule.label, "pattern": rule.pattern, "vault": rule.vault}
            for rule in plan.ordered_rules()
        ],
    }
