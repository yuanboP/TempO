"""Layout markup for stencil plates.

A plate source is plain text with three kinds of markup:

    {key}            a slot, replaced by the bound value
    {key|fallback}   a slot with a fallback used when the value is absent
    [when key]...[/when]
    [each key]...[/each]

Groups nest.  Everything else is literal text, newlines included.
"""

import re


class LayoutError(ValueError):
    """Raised when a plate source cannot be turned into a node tree."""


class Text:
    __slots__ = ("value",)

    def __init__(self, value):
        self.value = value

    def __repr__(self):
        return "Text(%r)" % (self.value,)


class Slot:
    __slots__ = ("key", "fallback")

    def __init__(self, key, fallback):
        self.key = key
        self.fallback = fallback

    def __repr__(self):
        return "Slot(%r, %r)" % (self.key, self.fallback)


class Group:
    __slots__ = ("kind", "key", "children")

    def __init__(self, kind, key, children):
        self.kind = kind
        self.key = key
        self.children = children

    def __repr__(self):
        return "Group(%r, %r, %d)" % (self.kind, self.key, len(self.children))


class Layout:
    __slots__ = ("children",)

    def __init__(self, children):
        self.children = children

    def __repr__(self):
        return "Layout(%d)" % (len(self.children),)


_MARKUP = re.compile(
    r"\{([a-z][a-z0-9_]*)(?:\|([^}]*))?\}"
    r"|\[(when|each)\s+([a-z][a-z0-9_]*)\]"
    r"|\[/(when|each)\]"
)

_KEY = re.compile(r"^[a-z][a-z0-9_]*$")


def _fold_text(chunk):
    """Collapse the runs of blanks a hand written plate is full of."""
    out = []
    for line in chunk.split("\n"):
        stripped = re.sub(r"[ \t]+", " ", line)
        out.append(stripped)
    return "\n".join(out)


def parse_layout(source):
    """Turn plate source into a :class:`Layout` node tree."""
    if not isinstance(source, str):
        raise LayoutError("plate source must be text")
    root = Layout([])
    stack = [root]
    pos = 0
    for match in _MARKUP.finditer(source):
        if match.start() > pos:
            stack[-1].children.append(Text(_fold_text(source[pos:match.start()])))
        pos = match.end()
        key = match.group(1)
        if key is not None:
            if not _KEY.match(key):
                raise LayoutError("bad slot key %r" % (key,))
            stack[-1].children.append(Slot(key, match.group(2)))
            continue
        opener = match.group(3)
        if opener is not None:
            group = Group(opener, match.group(4), [])
            stack[-1].children.append(group)
            stack.append(group)
            continue
        closer = match.group(5)
        if len(stack) == 1 or stack[-1].kind != closer:
            raise LayoutError("stray [/%s]" % (closer,))
        stack.pop()
    if pos < len(source):
        stack[-1].children.append(Text(_fold_text(source[pos:])))
    if len(stack) != 1:
        raise LayoutError("unclosed [%s %s]" % (stack[-1].kind, stack[-1].key))
    return root


def walk(node):
    """Yield ``node`` and every node beneath it, depth first."""
    yield node
    children = getattr(node, "children", None)
    if children:
        for child in children:
            for found in walk(child):
                yield found


def placeholder_names(source):
    """Every placeholder key named by ``source``, unique and in sorted order."""
    keys = set()
    for node in walk(parse_layout(source)):
        if isinstance(node, Slot):
            keys.add(node.key)
        elif isinstance(node, Group):
            keys.add(node.key)
    return sorted(keys)
