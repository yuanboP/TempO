"""The rig tree: clusters that hang from hoists, fixtures that hang from clusters."""


class Fixture:
    """One lamp on a clamp."""

    def __init__(self, tag, model, accessories=(), clamps=1):
        self.tag = tag
        self.model = model
        self.accessories = tuple(accessories)
        self.clamps = clamps

    def __repr__(self):
        return "Fixture(%r, %r)" % (self.tag, self.model)


class Cluster:
    """A length of truss on one hoist, holding fixtures or nested clusters."""

    def __init__(self, name, hoist, children=()):
        self.name = name
        self.hoist = hoist
        self.children = list(children)

    def __repr__(self):
        return "Cluster(%r, hoist=%r, %d children)" % (
            self.name,
            self.hoist,
            len(self.children),
        )


def walk(node):
    """Yield node and every descendant, parents before children."""
    yield node
    if isinstance(node, Cluster):
        for child in node.children:
            for item in walk(child):
                yield item


def clusters(node):
    """Yield every cluster at or below node."""
    for item in walk(node):
        if isinstance(item, Cluster):
            yield item


def fixtures(node):
    """Yield every fixture at or below node."""
    for item in walk(node):
        if isinstance(item, Fixture):
            yield item


def depth_of(root, target):
    """How many hoists sit between root and target, or -1 if unrelated."""

    def search(node, level):
        if node is target:
            return level
        if isinstance(node, Cluster):
            for child in node.children:
                found = search(child, level + 1)
                if found >= 0:
                    return found
        return -1

    return search(root, 0)
