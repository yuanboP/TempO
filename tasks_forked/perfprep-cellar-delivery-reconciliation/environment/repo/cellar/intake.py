"""Reading delivery manifests off the loading bay."""

from .records import parse_row


def parse_manifest(text):
    """Bottles from a manifest: one stock row per non blank, non comment line."""
    bottles = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        bottles.append(parse_row(line))
    return bottles


def manifest_summary(bottles):
    """Bottle counts per producer as written, sorted by producer."""
    counts = {}
    for bottle in bottles:
        counts[bottle.producer] = counts.get(bottle.producer, 0) + 1
    return sorted(counts.items())


def manifest_vintages(bottles):
    """Sorted set of vintages appearing on a manifest."""
    return sorted({bottle.vintage for bottle in bottles})
