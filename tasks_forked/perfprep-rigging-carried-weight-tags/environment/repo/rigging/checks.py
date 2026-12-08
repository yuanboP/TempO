"""Pre-flight checks run before anything leaves the deck."""

from .loads import LoadIndex
from .truss import clusters


def overloaded(root, margin=0.0):
    """Clusters whose hoist rating is not met, worst first."""
    index = LoadIndex.build(root)
    found = []
    for cluster in clusters(root):
        carried = index.load_of(cluster)
        if carried > cluster.hoist - margin:
            found.append((cluster.name, carried, cluster.hoist))
    found.sort(key=lambda row: (row[2] - row[1], row[0]))
    return found


def spare_capacity(root):
    """Kilograms still available on each hoist, keyed by cluster name."""
    index = LoadIndex.build(root)
    spare = {}
    for cluster in clusters(root):
        spare[cluster.name] = round(cluster.hoist - index.load_of(cluster), 3)
    return spare
