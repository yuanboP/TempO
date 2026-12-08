"""Single-shot lookups against a bundle."""

from .manifest import Manifest
from .sealing import short


def seal_for(store, bundle_id):
    """Seal of one bundle."""
    return Manifest.for_bundle(store, bundle_id).seal


def verify_receipt(store, receipt):
    """True when a receipt still matches the bundle it names."""
    return receipt.get("seal") == seal_for(store, receipt["bundle"])


def describe_bundle(store, bundle_id):
    manifest = Manifest.for_bundle(store, bundle_id)
    return {
        "bundle": manifest.bundle.bundle_id,
        "label": manifest.bundle.label,
        "leaves": manifest.count,
        "weight": manifest.weight(),
        "seal": manifest.seal,
        "short": short(manifest.seal),
    }
