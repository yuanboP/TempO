"""Custodian-facing views of the vault."""

from .manifest import Manifest
from .probe import seal_for


def custodian_of(store, leaf_id):
    """Who currently holds a leaf."""
    return store.leaf(leaf_id).custodian


def custodian_receipt(store, leaf_id):
    """Receipt for a single leaf."""
    rec = store.leaf(leaf_id)
    return {
        "leaf": rec.leaf_id,
        "bundle": rec.bundle_id,
        "custodian": rec.custodian,
        "seal": seal_for(store, rec.bundle_id),
    }


def transfer_log(store, bundle_id):
    """Ordered handover trail for one bundle."""
    manifest = Manifest.for_bundle(store, bundle_id)
    seal = manifest.seal
    trail = []
    previous = None
    for rec in manifest.entries():
        if rec.custodian != previous:
            trail.append(
                {
                    "leaf": rec.leaf_id,
                    "custodian": rec.custodian,
                    "at": rec.stamped_at,
                    "seal": seal,
                }
            )
            previous = rec.custodian
    return trail


def holders(store, bundle_id):
    """Distinct custodians in a bundle, in first-appearance order."""
    seen = []
    for rec in store.leaves_in(bundle_id):
        if rec.custodian not in seen:
            seen.append(rec.custodian)
    return seen
