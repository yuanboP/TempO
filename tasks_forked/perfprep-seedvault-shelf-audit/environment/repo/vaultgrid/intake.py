"""Intake desk: what happens when material arrives at the vault."""

from . import shelves


class RejectedArrival(Exception):
    """Raised when an arrival cannot be stored under the active policy."""


def place_one(policy, accession):
    """Placement for a single accession under ``policy``, or ``None``."""
    return shelves.ShelfPlan.from_policy(policy).assign(accession)


def place_batch(policy, accessions):
    """Vault name for each accession, ``None`` where nothing claims it."""
    plan = shelves.ShelfPlan.from_policy(policy)
    vaults = []
    for accession in accessions:
        placement = plan.assign(accession)
        vaults.append(placement.vault if placement is not None else None)
    return vaults


def accept_arrival(policy, accession):
    """Accept one crate at the desk, raising when the policy refuses it."""
    placement = place_one(policy, accession)
    if placement is None:
        raise RejectedArrival(accession)
    return placement


def daily_intake_log(policy, arrivals):
    """Log lines for ``(accession, received_at)`` pairs, in arrival order."""
    plan = shelves.ShelfPlan.from_policy(policy)
    lines = []
    for accession, received_at in arrivals:
        placement = plan.assign(accession)
        lines.append(
            {
                "accession": accession,
                "received_at": received_at,
                "vault": placement.vault if placement is not None else None,
                "shelf": placement.shelf if placement is not None else None,
            }
        )
    return lines


def free_shelves(policy, accessions):
    """Remaining shelf count per vault after storing ``accessions``."""
    plan = shelves.ShelfPlan.from_policy(policy)
    remaining = {}
    for rule in plan.ordered_rules():
        remaining.setdefault(rule.vault, 0)
        remaining[rule.vault] += rule.capacity
    for accession in accessions:
        placement = plan.assign(accession)
        if placement is not None and placement.vault in remaining:
            remaining[placement.vault] -= 1
    return remaining
