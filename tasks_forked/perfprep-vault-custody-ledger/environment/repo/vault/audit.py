"""Reconciliation reports over bundles."""

from .manifest import Manifest


def reconcile_bundle(store, bundle_id):
    """One row per leaf in a bundle, each carrying the bundle seal."""
    manifest = Manifest.for_bundle(store, bundle_id)
    seal = manifest.seal
    rows = []
    for position, rec in enumerate(manifest.entries(), start=1):
        rows.append(
            {
                "leaf": rec.leaf_id,
                "position": position,
                "custodian": rec.custodian,
                "seal": seal,
            }
        )
    return rows


def drift_report(store, bundle_ids):
    """Flatten several bundles into one stream of sealed rows."""
    out = []
    for bundle_id in bundle_ids:
        manifest = Manifest.for_bundle(store, bundle_id)
        seal = manifest.seal
        for rec in manifest.entries():
            out.append({"bundle": bundle_id, "leaf": rec.leaf_id, "seal": seal})
    return out


def bundle_totals(store):
    """Leaf count and byte weight per bundle."""
    totals = {}
    for bundle_id in store.bundle_ids():
        manifest = Manifest.for_bundle(store, bundle_id)
        totals[bundle_id] = {"leaves": manifest.count, "weight": manifest.weight()}
    return totals
