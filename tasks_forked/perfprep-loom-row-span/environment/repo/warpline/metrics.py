"""Warp-end arithmetic for motif blocks."""

from .motif import Band, Pick, Repeat, children_of


def _post_order(root):
    out = []
    stack = [(root, False)]
    while stack:
        node, expanded = stack.pop()
        if expanded:
            out.append(node)
            continue
        stack.append((node, True))
        for child in reversed(children_of(node)):
            stack.append((child, False))
    return out


def _accumulate(root):
    """Warp ends for every block in the subtree rooted at ``root``."""
    ends = {}
    for node in _post_order(root):
        if isinstance(node, Pick):
            ends[node.uid] = node.ends
        elif isinstance(node, Band):
            ends[node.uid] = sum(ends[c.uid] for c in node.children)
        elif isinstance(node, Repeat):
            ends[node.uid] = node.count * ends[node.child.uid]
        else:
            raise TypeError("unknown block %r" % (node,))
    return ends


def measure_ends(block):
    """Warp ends covered by ``block``."""
    return _accumulate(block)[block.uid]


def ends_of(block):
    """Warp ends covered by ``block``."""
    return measure_ends(block)


class EndsTable:
    """Warp ends for a whole draft, resolved together."""

    def __init__(self, ends):
        self._ends = ends

    @classmethod
    def build(cls, root):
        return cls(_accumulate(root))

    def of(self, block):
        return self._ends[block.uid]

    def __len__(self):
        return len(self._ends)
