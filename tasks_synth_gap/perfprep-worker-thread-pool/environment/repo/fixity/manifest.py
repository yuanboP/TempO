"""Manifest files mapping paths to digests."""


def write_manifest(entries, path):
    """Write entries as digest/path lines sorted by path."""
    with open(path, "w", encoding="utf-8") as fh:
        for rel in sorted(entries):
            fh.write("%s  %s\n" % (entries[rel], rel))


def load_manifest(path):
    """Load a manifest written by write_manifest."""
    entries = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line:
                continue
            digest, sep, rel = line.partition("  ")
            if not sep:
                raise ValueError("malformed manifest line: %r" % line)
            entries[rel] = digest
    return entries


def diff_manifests(old, new):
    """Return (added, removed, changed) path lists between two manifests."""
    added = sorted(rel for rel in new if rel not in old)
    removed = sorted(rel for rel in old if rel not in new)
    changed = sorted(rel for rel in old if rel in new and old[rel] != new[rel])
    return added, removed, changed
