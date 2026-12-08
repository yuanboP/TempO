"""The hang plan the crew works from on the deck."""

from .loads import LoadIndex
from .truss import Cluster, Fixture


def plan_hangs(root):
    """Nested dictionaries describing what flies where."""
    index = LoadIndex.build(root)
    return _describe(root, index)


def _describe(node, index):
    if isinstance(node, Fixture):
        return {
            "tag": node.tag,
            "model": node.model,
            "load": index.load_of(node),
        }
    return {
        "cluster": node.name,
        "hoist": node.hoist,
        "load": index.load_of(node),
        "children": [_describe(child, index) for child in node.children],
    }


def hang_order(root):
    """Cluster names in the order the crew should fly them, heaviest first."""
    index = LoadIndex.build(root)
    named = [(index.load_of(c), c.name) for c in _cluster_list(root)]
    named.sort(key=lambda pair: (-pair[0], pair[1]))
    return [name for _, name in named]


def _cluster_list(node):
    out = []
    if isinstance(node, Cluster):
        out.append(node)
        for child in node.children:
            out.extend(_cluster_list(child))
    return out
