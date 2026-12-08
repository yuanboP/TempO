"""The block tree a weaving draft is written in."""


class Block:
    """One block of a draft.

    A block carries warp threads of its own, holds child blocks, or both.
    ``repeat`` multiplies whatever the block contains.
    """

    __slots__ = ("name", "threads", "shafts", "repeat", "children")

    def __init__(self, name, threads=0, shafts=(), repeat=1, children=()):
        self.name = name
        self.threads = int(threads)
        self.shafts = tuple(shafts)
        self.repeat = int(repeat)
        self.children = tuple(children)

    @property
    def is_leaf(self):
        return not self.children

    def __repr__(self):
        return "Block(%r, threads=%d, repeat=%d, children=%d)" % (
            self.name,
            self.threads,
            self.repeat,
            len(self.children),
        )


class Draft:
    """A named draft: a title and the block it is rooted at."""

    __slots__ = ("title", "root")

    def __init__(self, title, root):
        self.title = title
        self.root = root

    def __repr__(self):
        return "Draft(%r, %r)" % (self.title, self.root.name)


def walk(block):
    """Pre-order iteration over ``block`` and everything under it."""
    yield block
    for child in block.children:
        yield from walk(child)


def paths(block, prefix=None):
    """Pre-order iteration yielding ``(dotted_path, block)`` pairs."""
    prefix = block.name if prefix is None else prefix
    yield prefix, block
    for child in block.children:
        yield from paths(child, prefix + "." + child.name)
