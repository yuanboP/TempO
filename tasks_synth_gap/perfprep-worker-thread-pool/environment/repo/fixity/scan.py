"""Directory scanning."""

import os


def scan_tree(service, root):
    """Return a mapping of relative path to digest for every file under root."""
    entries = {}
    with service.pool.lease() as worker:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames.sort()
            for name in sorted(filenames):
                full = os.path.join(dirpath, name)
                rel = os.path.relpath(full, root)
                entries[rel] = worker.digest(full, service.algorithm)
    return entries
